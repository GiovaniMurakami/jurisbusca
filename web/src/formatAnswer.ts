const CNJ = /\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}/;

const CAMPO =
  /^(?:n[úu]mero do processo|processo|classe|órgão julgador|orgao julgador|data do julgamento|data de registro|relator(?:\s*\(a\))?|link)\s*:/i;

const PROCESSO = /^(?:\d{1,2}\.\s*)?(?:n[úu]mero do processo|processo)\s*:/i;

const QUEBRA_CAMPO =
  /(?<![;:.?])[ \t]+(?=(?:\*\*)?(?:N[úu]mero do [Pp]rocesso|Processo|Classe|Órgão [Jj]ulgador|Orgao [Jj]ulgador|Data do [Jj]ulgamento|Data de [Rr]egistro|Relator(?:\s*\(a\))?|Link)(?:\*\*)?\s*:)/g;

export function semMarcacao(linha: string): string {
  return linha.replace(/\*\*/g, "").trim();
}

export function ehCampo(linha: string): boolean {
  return CAMPO.test(semMarcacao(linha));
}

export function urlDeCampo(linha: string): string | null {
  if (!/^link\s*:/i.test(semMarcacao(linha))) {
    return null;
  }
  const achado = linha.match(/https:\/\/[^\s)\]]+/);
  return achado?.[0] ?? null;
}

export function prepararResposta(texto: string): string {
  const linhas = quebrarCampos(texto);
  const processos = linhas.flatMap((linha, indice) => {
    const numero = numeroDeProcesso(linha);
    return numero ? [{ indice, numero }] : [];
  });
  if (processos.length === 0) {
    return limpar(linhas);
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
  linhas.forEach((linha, indice) => {
    const numero = numeroDeProcesso(linha);
    if (numero) {
      saida.push(linha);
      const ementa = melhor.get(numero);
      if (ementa && !colocada.has(numero)) {
        saida.push(`Ementa: ${ementa}`);
        colocada.add(numero);
      }
      return;
    }
    const corpo = corpoEmenta(linha);
    if (corpo !== null) {
      if (escolhidas.has(corpo) || [...escolhidas].some((inteira) => trecho(corpo, inteira))) {
        return;
      }
      if ([...faixa.values()].some((intervalo) => indice > intervalo.inicio && indice < intervalo.fim)) {
        return;
      }
      saida.push(`Ementa: ${corpo}`);
      return;
    }
    saida.push(linha);
  });
  return limpar(saida);
}

function quebrarCampos(texto: string): string[] {
  return texto
    .split("\n")
    .flatMap((linha) => linha.replace(QUEBRA_CAMPO, "\n").split("\n"));
}

function numeroDeProcesso(linha: string): string | null {
  const limpa = semMarcacao(linha);
  if (!PROCESSO.test(limpa)) {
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
  return /Caso em Exame|Questão em Discussão|Razões de Decidir/.test(texto) && texto.length < 400 && !CNJ.test(texto);
}

function limpar(linhas: string[]): string {
  return linhas.join("\n").replace(/\n{3,}/g, "\n\n").trim();
}
