const CNJ = /\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}/;

const ROTULO =
  /(?:n[úu]mero do processo|processo|classe|órgão julgador|orgao julgador|data do julgamento|data de registro|relator(?:\s*\(a\))?|link)\s*:/gi;

const CAMPO =
  /^(?:(?:\d{1,2}\.\s*)?(?:n[úu]mero do processo|processo)|classe|órgão julgador|orgao julgador|data do julgamento|data de registro|relator(?:\s*\(a\))?|link)\s*:/i;

const PROCESSO = /^(?:\d{1,2}\.\s*)?(?:n[úu]mero do processo|processo)\s*:/i;

// "do " impede cortar "Número do Processo" no espaço antes de Processo.
const QUEBRA_CAMPO =
  /(?<!do)(?<![;:.?])[ \t]+(?=(?:\*\*)?(?:N[úu]mero do [Pp]rocesso|Processo|Classe|Órgão [Jj]ulgador|Orgao [Jj]ulgador|Data do [Jj]ulgamento|Data de [Rr]egistro|Relator(?:\s*\(a\))?|Link)(?:\*\*)?\s*:)/g;

export function semMarcacao(linha: string): string {
  return linha.replace(/\*\*/g, "").trim();
}

export function ehCampo(linha: string): boolean {
  const limpa = semMarcacao(linha);
  if (!CAMPO.test(limpa)) {
    return false;
  }
  // A citação no fim da ementa junta vários rótulos na mesma linha.
  return rotulos(limpa) === 1;
}

export function urlDeCampo(linha: string): string | null {
  if (!/^link\s*:/i.test(semMarcacao(linha))) {
    return null;
  }
  const achado = linha.match(/https:\/\/[^\s)\]]+/);
  return achado?.[0] ?? null;
}

export function prepararResposta(texto: string): string {
  const linhas = colarCitacao(quebrarCampos(limparMarcacao(texto)));
  const processos = linhas.flatMap((linha, indice) => {
    const numero = numeroDeProcesso(linha);
    return numero ? [{ indice, numero }] : [];
  });
  if (processos.length === 0) {
    return fechar(linhas);
  }

  const numeros = new Set(processos.map((item) => item.numero));
  const ementas = linhas.flatMap((linha, indice) => {
    const corpo = corpoEmenta(linha);
    if (corpo === null) {
      return [];
    }
    return [{ indice, corpo, dono: donoDaEmenta(corpo, numeros) }];
  });
  const melhor = new Map<string, string>();
  for (const item of ementas) {
    if (!item.dono) {
      continue;
    }
    const atual = melhor.get(item.dono);
    if (!atual || item.corpo.length > atual.length) {
      melhor.set(item.dono, item.corpo);
    }
  }

  const faixa = new Map<string, { inicio: number; fim: number }>();
  processos.forEach((item, ordem) => {
    const fim = processos[ordem + 1]?.indice ?? linhas.length;
    faixa.set(item.numero, { inicio: item.indice, fim });
  });

  for (const [numero, intervalo] of faixa) {
    const base = melhor.get(numero);
    const fragmentos = ementas
      .filter((item) => !item.dono && item.indice > intervalo.inicio && item.indice < intervalo.fim)
      .map((item) => item.corpo);
    if (base) {
      melhor.set(numero, completar(base, fragmentos));
      continue;
    }
    const proprias = fragmentos.filter((item) => !ehRoteiro(item) || fragmentos.length === 1);
    const escolhida = proprias.sort((a, b) => b.length - a.length)[0];
    if (escolhida) {
      melhor.set(numero, escolhida);
    }
  }

  const escolhidas = new Set(melhor.values());
  const colocada = new Set<string>();
  const saida: string[] = [];
  for (const linha of linhas) {
    const numero = numeroDeProcesso(linha);
    if (numero) {
      saida.push(linha);
      const ementa = melhor.get(numero);
      if (ementa && !colocada.has(numero)) {
        saida.push(`Ementa: ${ementa}`);
        colocada.add(numero);
      }
      continue;
    }
    const corpo = corpoEmenta(linha);
    if (corpo !== null) {
      if (escolhidas.has(corpo) || [...escolhidas].some((inteira) => trecho(corpo, inteira))) {
        continue;
      }
      saida.push(`Ementa: ${corpo}`);
      continue;
    }
    saida.push(linha);
  }
  return fechar(numerarProcessos(recolherSoltos(saida)));
}

const FECHAMENTO = [
  "Próximos passos",
  "",
  "Caso queira explorar mais julgados ou refinar a busca, dá para ajustar o recorte e manter o tema.",
  "",
  "- Período: datas de início e fim do julgamento.",
  "- Classe: o tipo de processo, como uma apelação.",
  "- Expressão mais específica: um termo mais estreito da ementa.",
  "",
  "Se precisar de outro recorte, é só dizer.",
].join("\n");

function fechar(linhas: string[]): string {
  return garantirPassos(limpar(juntarLink(linhas)));
}

function garantirPassos(texto: string): string {
  const temProcesso = texto.split("\n").some((linha) => PROCESSO.test(semMarcacao(linha)));
  if (/próximos passos/i.test(texto) || !temProcesso) {
    return texto;
  }
  return `${texto}\n\n${FECHAMENTO}`;
}

function juntarLink(linhas: string[]): string[] {
  const saida: string[] = [];
  for (let indice = 0; indice < linhas.length; indice += 1) {
    const limpa = semMarcacao(linhas[indice]);
    if (/^link\s*:\s*$/i.test(limpa)) {
      const seguinte = (linhas[indice + 1] ?? "").trim();
      const url = seguinte.match(/^(?:\*\*)?(?:link:\s*)?(https:\/\/\S+?)(?:\*\*)?$/i);
      if (url) {
        saida.push(`Link: ${url[1]}`);
        indice += 1;
        continue;
      }
    }
    saida.push(linhas[indice].replace(/^\*\*(Link:)\*\*$/i, "$1"));
  }
  return saida;
}

function colarCitacao(linhas: string[]): string[] {
  const saida: string[] = [];
  for (const linha of linhas) {
    const limpa = semMarcacao(linha).replace(/\s+/g, " ").trim();
    const indice = ultimoPreenchido(saida);
    const anterior = indice < 0 ? "" : saida[indice];
    const anteriorLimpa = semMarcacao(anterior).replace(/\s+/g, " ").trim();
    const continuaNumero = /n[úu]mero do$/i.test(anteriorLimpa) && /^processo\s*:/i.test(limpa);
    const repeteCitacao = ehCitacao(limpa) && anteriorLimpa.length > 0 && !ehCampo(anterior) && !ehFechamento(anteriorLimpa);
    if (indice >= 0 && (continuaNumero || repeteCitacao)) {
      const numero = limpa.match(CNJ)?.[0];
      if (repeteCitacao && numero && anteriorLimpa.includes(numero)) {
        continue;
      }
      if (!anteriorLimpa.includes(limpa)) {
        saida[indice] = `${anterior.replace(/\s+$/, "")} ${limpa}`.replace(/[ \t]+/g, " ");
      }
      continue;
    }
    saida.push(linha);
  }
  return saida;
}

function ultimoPreenchido(linhas: string[]): number {
  for (let indice = linhas.length - 1; indice >= 0; indice -= 1) {
    if (linhas[indice].trim()) {
      return indice;
    }
  }
  return -1;
}

function numerarProcessos(linhas: string[]): string[] {
  let ordem = 0;
  return linhas.map((linha) => {
    const limpa = semMarcacao(linha);
    if (!PROCESSO.test(limpa) || rotulos(limpa) !== 1) {
      return linha;
    }
    ordem += 1;
    const semNumero = linha.replace(/^\s*\d{1,2}\.\s*/, "");
    return `${ordem}. ${semNumero.trimStart()}`;
  });
}

function quebrarCampos(texto: string): string[] {
  return texto.split("\n").flatMap((linha) => {
    if (/^\s*Ementa:/i.test(linha) || ehFechamento(semMarcacao(linha))) {
      return [linha];
    }
    return linha.replace(QUEBRA_CAMPO, "\n").split("\n");
  });
}

function limparMarcacao(texto: string): string {
  return texto
    .replace(/<\/?[a-z][^>\n]*>/gi, "")
    .replace(/<\/(?:em|strong|b|i|span|div|p|br)>/gi, "")
    .replace(/(^|[\s(])(?:em|strong|b|i|span|div|br)>/gi, "$1");
}

function rotulos(linha: string): number {
  return linha.match(ROTULO)?.length ?? 0;
}

function recolherSoltos(linhas: string[]): string[] {
  const saida: string[] = [];
  let ementaIndice = -1;
  for (const linha of linhas) {
    const limpa = semMarcacao(linha).replace(/\s+/g, " ").trim();
    if (/^ementa:\s*$/i.test(limpa)) {
      continue;
    }
    if (/^ementa:/i.test(limpa)) {
      saida.push(`Ementa: ${limpa.slice("Ementa:".length).trim()}`);
      ementaIndice = saida.length - 1;
      continue;
    }
    if (PROCESSO.test(limpa) && ehCampo(linha)) {
      saida.push(linha);
      ementaIndice = -1;
      continue;
    }
    if (!limpa || ehCampo(linha) || /^(?:https:\/\/|link:)/i.test(limpa)) {
      saida.push(linha);
      continue;
    }
    if (ehFechamento(limpa)) {
      saida.push(linha);
      ementaIndice = -1;
      continue;
    }
    if (ementaIndice < 0) {
      saida.push(linha);
      continue;
    }
    const atual = saida[ementaIndice].slice("Ementa:".length).trim();
    if (ehCitacao(limpa)) {
      const numero = limpa.match(CNJ)?.[0];
      if (numero && atual.includes(numero)) {
        const resto = limpa.match(/\)\s*(.+)$/)?.[1]?.trim() ?? "";
        if (resto && !atual.includes(resto)) {
          saida[ementaIndice] = `Ementa: ${atual} ${resto}`.replace(/\s+/g, " ");
        }
        continue;
      }
    }
    if (ehRoteiro(limpa) && limpa.length < 80) {
      continue;
    }
    if (!atual.includes(limpa)) {
      saida[ementaIndice] = `Ementa: ${atual} ${limpa}`.replace(/\s+/g, " ");
    }
  }
  return saida;
}

function ehCitacao(linha: string): boolean {
  const limpa = semMarcacao(linha).replace(/\s+/g, " ").trim();
  if (/^ementa:/i.test(limpa) || ehFechamento(limpa)) {
    return false;
  }
  return /^processo\s*:/i.test(limpa) && rotulos(limpa) >= 2;
}

export function ehFechamento(linha: string): boolean {
  const limpa = semMarcacao(linha)
    .replace(/^#{1,6}\s+/, "")
    .replace(/\s+/g, " ")
    .trim();
  return /^(?:próximos passos|caso queira|se precisar|para (?:refinar|reduzir|pedir|continuar)|se quiser|a busca é ampla|(?:[-*]|\d{1,2}\.)\s+(?:período|classe|comarca|expressão)\b)/i.test(limpa);
}

function numeroDeProcesso(linha: string): string | null {
  const limpa = semMarcacao(linha);
  if (!PROCESSO.test(limpa) || rotulos(limpa) !== 1) {
    return null;
  }
  return limpa.match(CNJ)?.[0] ?? null;
}

function corpoEmenta(linha: string): string | null {
  const limpa = linha.trim();
  if (!limpa.startsWith("Ementa:")) {
    return null;
  }
  const corpo = limpa.slice("Ementa:".length).trim().replace(/\s+/g, " ");
  return corpo || null;
}

function donoDaEmenta(corpo: string, numeros: Set<string>): string | null {
  const encontrados = [...corpo.matchAll(new RegExp(CNJ.source, "g"))]
    .map((achado) => achado[0])
    .filter((numero) => numeros.has(numero));
  return encontrados.at(-1) ?? null;
}

function completar(base: string, fragmentos: string[]): string {
  const extras = fragmentos.filter(
    (fragmento) =>
      fragmento.length <= 180 &&
      !ehRoteiro(fragmento) &&
      !base.includes(fragmento) &&
      !base.startsWith(fragmento),
  );
  if (extras.length === 0) {
    return base;
  }
  return `${extras.join(" ")} ${base}`.replace(/\s+/g, " ").trim();
}

function trecho(fragmento: string, inteira: string): boolean {
  return fragmento !== inteira && (inteira.includes(fragmento) || ehRoteiro(fragmento));
}

function ehRoteiro(texto: string): boolean {
  return /caso em exame|questão em discussão|razões de decidir/i.test(texto) && texto.length < 400 && !CNJ.test(texto);
}

function limpar(linhas: string[]): string {
  return linhas.join("\n").replace(/\n{3,}/g, "\n\n").trim();
}

const VAZIO_PASSO = /datas de início e fim|tipo de processo, como uma apelação|termo mais estreito da ementa/i;

const OPERADORES = new Set(["ou", "não", "nao", "e"]);

const ACENTO: Record<string, string> = {
  a: "aáàâãä",
  e: "eéèêë",
  i: "iíìîï",
  o: "oóòôõö",
  u: "uúùûü",
  c: "cç",
  n: "nñ",
};

export type RecortePedido = {
  confirmar?: boolean;
  sem_periodo?: boolean;
  qualquer_classe?: boolean;
  repetir?: boolean;
  pagina?: number;
};

export type AcaoDaResposta = { rotulo: string; frase: string; recorte?: RecortePedido };

export type TrechoDestacado = { texto: string; destaque: boolean };

export function termosDaConsulta(texto: string): string[] {
  const vistos = new Set<string>();
  const termos: string[] = [];
  for (const match of texto.matchAll(/(?:ementa|expressão)\s+"([^"]+)"/gi)) {
    for (const bruto of match[1].split(/\s+/)) {
      const palavra = bruto.replace(/^[^0-9A-Za-zÀ-ÿ]+|[^0-9A-Za-zÀ-ÿ]+$/g, "");
      const chave = palavra.toLocaleLowerCase("pt-BR");
      if (palavra.length < 3 || OPERADORES.has(chave) || vistos.has(chave)) {
        continue;
      }
      vistos.add(chave);
      termos.push(palavra);
    }
  }
  return termos;
}

export function partirDestaque(texto: string, termos: string[]): TrechoDestacado[] {
  const padrao = padraoDosTermos(termos);
  if (!padrao) {
    return [{ texto, destaque: false }];
  }
  const partes: TrechoDestacado[] = [];
  let cursor = 0;
  for (const match of texto.matchAll(padrao)) {
    const inicio = match.index ?? 0;
    if (inicio > cursor) {
      partes.push({ texto: texto.slice(cursor, inicio), destaque: false });
    }
    partes.push({ texto: match[0], destaque: true });
    cursor = inicio + match[0].length;
  }
  if (cursor < texto.length) {
    partes.push({ texto: texto.slice(cursor), destaque: false });
  }
  return partes.length ? partes : [{ texto, destaque: false }];
}

export function acoesDaResposta(texto: string): AcaoDaResposta[] {
  if (/pode pesquisar assim/i.test(texto)) {
    return [{ rotulo: "Pesquisar assim", frase: "pesquisar", recorte: { confirmar: true } }];
  }
  const semJulgado = /não encontrou julgados/i.test(texto);
  const classeFora = /decisões eram dessa classe/i.test(texto);
  if ((!semJulgado && !classeFora) || PROCESSO.test(texto)) {
    return [];
  }
  const acoes: AcaoDaResposta[] = [];
  if (semJulgado) {
    acoes.push({ rotulo: "Sem período", frase: "sem período", recorte: { sem_periodo: true } });
  }
  acoes.push({ rotulo: "Qualquer classe", frase: "qualquer classe", recorte: { qualquer_classe: true } });
  return acoes;
}

function escapeRegExp(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function padraoDosTermos(termos: string[]): RegExp | null {
  if (termos.length === 0) {
    return null;
  }
  const corpo = termos.map((termo) =>
    [...termo.normalize("NFC")].map((char) => {
      const base = char.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
      const grupo = ACENTO[base];
      if (grupo) {
        return `[${grupo}${grupo.toUpperCase()}]`;
      }
      return escapeRegExp(char);
    }).join(""),
  ).join("|");
  return new RegExp(`(?<![\\p{L}\\p{N}])(?:${corpo})(?![\\p{L}\\p{N}])`, "giu");
}

export function fraseDoPasso(item: string): string | null {
  const limpo = semMarcacao(item).replace(/\.$/, "").trim();
  const periodo = limpo.match(/^período:\s*(.+)$/i);
  if (periodo) {
    const valor = periodo[1].trim();
    return VAZIO_PASSO.test(valor) ? null : valor;
  }
  const classe = limpo.match(/^classe:\s*(.+)$/i);
  if (classe) {
    const valor = classe[1].trim();
    return VAZIO_PASSO.test(valor) ? null : valor;
  }
  const expressao = limpo.match(/^expressão mais específica:\s*(.+)$/i);
  if (expressao) {
    const valor = expressao[1].trim().replace(/^["“]|["”]$/g, "");
    return VAZIO_PASSO.test(valor) ? null : `também ${valor}`;
  }
  return null;
}

export function paginaDaConsulta(texto: string): number {
  const pagina = texto.match(/página\s+([123])\b/i);
  return pagina ? Number(pagina[1]) : 1;
}

export function podeVerMais(texto: string): boolean {
  if (!/amostra|busca é ampla/i.test(texto)) {
    return false;
  }
  return paginaDaConsulta(texto) < 3;
}

export function partirResposta(texto: string): { antes: string; decisoes: string[]; depois: string } {
  const linhas = texto.split("\n");
  const inicioPassos = linhas.findIndex((linha) => {
    const limpa = semMarcacao(linha).replace(/^#{1,3}\s+/, "").trim();
    return /^próximos passos$/i.test(limpa);
  });
  const corpo = inicioPassos >= 0 ? linhas.slice(0, inicioPassos) : linhas;
  const depois = inicioPassos >= 0 ? linhas.slice(inicioPassos).join("\n").trim() : "";
  const decisoes: string[] = [];
  const intro: string[] = [];
  let atual: string[] | null = null;
  for (const linha of corpo) {
    if (PROCESSO.test(semMarcacao(linha))) {
      if (atual) {
        decisoes.push(atual.join("\n").trim());
      }
      atual = [linha];
      continue;
    }
    if (atual) {
      atual.push(linha);
    } else {
      intro.push(linha);
    }
  }
  if (atual) {
    decisoes.push(atual.join("\n").trim());
  }
  return { antes: intro.join("\n").trim(), decisoes, depois };
}
