import type { Mensagem } from "./api";
import { prepararResposta, semMarcacao } from "./formatAnswer";

export type Decisao = {
  processo: string;
  classe: string;
  relator: string;
  orgao: string;
  data: string;
  ementa: string;
  link: string;
};

export type Verificacao = { ok: boolean; texto: string };

export type Conferencia = { ok: boolean; motivo: string; itens: Verificacao[] };

const CAMPO =
  /^(?:\d{1,2}\.\s*)?(n[úu]mero do processo|processo|classe|relator(?:\(a\))?|[óo]rg[ãa]o julgador|data d[eo] julgamento|link|ementa)\s*:\s*(.*)$/i;

// Código do tribunal no número CNJ (Resolução CNJ 65/2008): J.TR.
const RAMOS: Record<string, string> = {
  TJAC: "01",
  TJAL: "02",
  TJAM: "04",
  TJBA: "05",
  TJDFT: "07",
  TJES: "08",
  TJMS: "12",
  TJPA: "14",
  TJSC: "24",
  TJSP: "26",
};

export function lerDecisao(bloco: string): Decisao {
  const decisao: Decisao = { processo: "", classe: "", relator: "", orgao: "", data: "", ementa: "", link: "" };
  let naEmenta = false;
  const ementa: string[] = [];
  for (const bruta of bloco.split("\n")) {
    const linha = semMarcacao(bruta).trim();
    if (!linha) {
      continue;
    }
    const campo = linha.match(CAMPO);
    if (!campo) {
      if (naEmenta) {
        ementa.push(linha);
      }
      continue;
    }
    const nome = campo[1].toLocaleLowerCase("pt-BR");
    const valor = campo[2].trim();
    naEmenta = nome === "ementa";
    if (naEmenta) {
      ementa.push(valor);
    } else if (nome.includes("processo")) {
      decisao.processo = valor;
    } else if (nome === "classe") {
      decisao.classe = valor;
    } else if (nome.startsWith("relator")) {
      decisao.relator = valor;
    } else if (nome.includes("julgador")) {
      decisao.orgao = valor;
    } else if (nome.startsWith("data")) {
      decisao.data = valor;
    } else if (nome === "link") {
      decisao.link = valor.match(/https:\/\/\S+/)?.[0] ?? "";
    }
  }
  decisao.ementa = ementa.filter(Boolean).join(" ").replace(/\s+/g, " ").trim();
  return decisao;
}

/** O bloco sem as linhas de processo, classe, relator, órgão, data e link; a ementa e o resto ficam. */
export function semCampos(bloco: string): string {
  return bloco
    .split("\n")
    .filter((bruta) => {
      const linha = semMarcacao(bruta).trim();
      const campo = linha.match(CAMPO);
      if (campo) {
        return campo[1].toLocaleLowerCase("pt-BR") === "ementa";
      }
      return !/^(?:link:\s*)?https:\/\/\S+$/i.test(linha);
    })
    .join("\n");
}

export function tribunalDaResposta(texto: string): string {
  return texto.match(/Consulta n[oa] (T[JR][A-Z]{0,3}\d{0,2})\b/)?.[1] ?? "TJSP";
}

function mod97(digitos: string): number {
  let resto = 0;
  for (const digito of digitos) {
    resto = (resto * 10 + Number(digito)) % 97;
  }
  return resto;
}

function ramoEsperado(tribunal: string): { j: string; tr: string } | null {
  const trt = tribunal.match(/^TRT(\d{1,2})$/);
  if (trt) {
    return { j: "5", tr: trt[1].padStart(2, "0") };
  }
  return RAMOS[tribunal] ? { j: "8", tr: RAMOS[tribunal] } : null;
}

function hostConfere(link: string, tribunal: string): boolean {
  try {
    const host = new URL(link).hostname.toLowerCase();
    const sigla = `${tribunal.toLowerCase()}.jus.br`;
    if (host === sigla || host.endsWith(`.${sigla}`)) {
      return true;
    }
    return tribunal.startsWith("TRT") && host.endsWith("jt.jus.br");
  } catch {
    return false;
  }
}

/** Confere o dígito do número CNJ, o tribunal do número e o host do link. Sem número CNJ, não há o que conferir. */
export function conferir(decisao: Decisao, tribunal: string): Conferencia | null {
  const numero = decisao.processo.match(/^(\d{7})-(\d{2})\.(\d{4})\.(\d)\.(\d{2})\.(\d{4})$/);
  if (!numero) {
    return null;
  }
  const [, sequencia, digito, ano, ramo, regiao, origem] = numero;
  const itens: Verificacao[] = [];
  const digitoConfere = 98 - mod97(`${sequencia}${ano}${ramo}${regiao}${origem}00`) === Number(digito);
  itens.push({
    ok: digitoConfere,
    texto: digitoConfere
      ? "O dígito verificador do número CNJ confere."
      : "O dígito verificador do número CNJ não confere.",
  });
  const esperado = ramoEsperado(tribunal);
  if (esperado) {
    const doTribunal = esperado.j === ramo && esperado.tr === regiao;
    itens.push({
      ok: doTribunal,
      texto: doTribunal
        ? `O número indica o ${tribunal} (${ramo}.${regiao}).`
        : `O número indica outro tribunal (${ramo}.${regiao}), não o ${tribunal}.`,
    });
  }
  if (decisao.link) {
    const noSite = hostConfere(decisao.link, tribunal);
    itens.push({
      ok: noSite,
      texto: noSite ? `O link abre no site do ${tribunal}.` : `O link não fica no site do ${tribunal}.`,
    });
  }
  const falha = itens.find((item) => !item.ok);
  return {
    ok: !falha,
    motivo: falha ? falha.texto : `Número CNJ válido, do ${tribunal}, com o link no site do tribunal.`,
    itens,
  };
}

export function citacao(decisao: Decisao, tribunal: string, link = decisao.link): string {
  const partes = [`${tribunal}, ${[decisao.classe, decisao.processo].filter(Boolean).join(" ")}`];
  if (decisao.relator) {
    partes.push(`Rel. ${decisao.relator}`);
  }
  if (decisao.orgao) {
    partes.push(decisao.orgao);
  }
  if (decisao.data) {
    partes.push(`j. ${decisao.data}`);
  }
  let texto = `${partes.join(", ")}.`;
  if (decisao.ementa) {
    texto += `\n\nEmenta: ${decisao.ementa}`;
  }
  if (link) {
    texto += `\n\nDisponível em: ${link}`;
  }
  return texto;
}

export async function copiarTexto(texto: string): Promise<void> {
  try {
    await navigator.clipboard.writeText(texto);
    return;
  } catch {
    // A cópia pelo clipboard perde o clique depois de um pedido à API. O campo selecionado ainda copia.
    const area = document.createElement("textarea");
    area.value = texto;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.top = "0";
    area.style.left = "0";
    area.style.opacity = "0";
    document.body.append(area);
    area.focus();
    area.select();
    let copiou = false;
    try {
      copiou = document.execCommand("copy");
    } catch {
      copiou = false;
    }
    area.remove();
    if (!copiou) {
      throw new Error("Não foi possível copiar.");
    }
  }
}

const AVISO = "Pesquisa do que o tribunal publicou. Não é parecer jurídico.";

function dataDeHoje(): string {
  return new Date().toLocaleDateString("pt-BR");
}

export function conversaEmMarkdown(titulo: string, mensagens: Mensagem[]): string {
  const partes = [`# ${titulo}`, "", `Exportada do JurisBusca em ${dataDeHoje()}. ${AVISO}`];
  for (const mensagem of mensagens) {
    partes.push("");
    if (mensagem.papel === "user") {
      const corte = mensagem.tribunal ? ` (${mensagem.tribunal})` : "";
      partes.push(`## Pergunta${corte}`, "", mensagem.texto);
    } else {
      partes.push("## Resposta", "", prepararResposta(mensagem.texto).trim());
    }
  }
  return `${partes.join("\n")}\n`;
}

function escapar(texto: string): string {
  return texto.replace(/[&<>"]/g, (caractere) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[caractere]!);
}

function respostaEmHtml(texto: string): string {
  const blocos: string[] = [];
  for (const bruta of prepararResposta(texto).split("\n")) {
    const linha = semMarcacao(bruta).trim();
    if (!linha) {
      continue;
    }
    const link = linha.match(/^link:\s*(https:\/\/\S+)$/i);
    if (link) {
      blocos.push(`<p>Link: <a href="${escapar(link[1])}">${escapar(link[1])}</a></p>`);
    } else if (/^ementa:/i.test(linha)) {
      blocos.push(`<blockquote>${escapar(linha)}</blockquote>`);
    } else if (/^#{1,3}\s+/.test(linha) || /^próximos passos$/i.test(linha)) {
      blocos.push(`<h3>${escapar(linha.replace(/^#{1,3}\s+/, ""))}</h3>`);
    } else if (/^processo:/i.test(linha)) {
      blocos.push(`<p><b>${escapar(linha)}</b></p>`);
    } else {
      blocos.push(`<p>${escapar(linha)}</p>`);
    }
  }
  return blocos.join("\n");
}

export function conversaEmWord(titulo: string, mensagens: Mensagem[]): string {
  const corpo = mensagens
    .map((mensagem) => {
      if (mensagem.papel === "user") {
        const corte = mensagem.tribunal ? ` (${escapar(mensagem.tribunal)})` : "";
        return `<h2>Pergunta${corte}</h2>\n<p>${escapar(mensagem.texto)}</p>`;
      }
      return `<h2>Resposta</h2>\n${respostaEmHtml(mensagem.texto)}`;
    })
    .join("\n");
  return [
    '<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word">',
    `<head><meta charset="utf-8"><title>${escapar(titulo)}</title>`,
    "<style>body{font-family:Calibri,Arial,sans-serif;font-size:11pt}blockquote{margin:6pt 0 6pt 18pt;color:#333}h2{font-size:13pt;margin-top:16pt}</style>",
    "</head><body>",
    `<h1>${escapar(titulo)}</h1>`,
    `<p><i>Exportada do JurisBusca em ${dataDeHoje()}. ${AVISO}</i></p>`,
    corpo,
    "</body></html>",
  ].join("\n");
}

export function nomeDoArquivo(titulo: string, extensao: string): string {
  const base = titulo
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 60);
  return `${base || "conversa"}.${extensao}`;
}

export function baixar(nome: string, conteudo: string, tipo: string): void {
  const url = URL.createObjectURL(new Blob([conteudo], { type: tipo }));
  const ancora = document.createElement("a");
  ancora.href = url;
  ancora.download = nome;
  document.body.append(ancora);
  ancora.click();
  ancora.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
