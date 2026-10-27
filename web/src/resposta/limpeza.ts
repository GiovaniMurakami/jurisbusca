import { ehCampo } from "../formatAnswer";
import { pareceEmentaNumerada } from "./Trecho";

export function comQuebras(text: string): string {
  return text
    .split("\n")
    .map((linha) => (linha.trim().startsWith("Ementa:") || pareceEmentaNumerada(linha) ? linha : quebrarEnumeracao(linha)))
    .join("\n");
}

function quebrarEnumeracao(linha: string): string {
  return linha.replace(/\s+(?=\d{1,2}\.\s+(?:\*\*)?[A-Za-zÁÉÍÓÚÂÊÔÃÕÇ])/g, "\n");
}

export function semEmentaRepetida(text: string): string {
  const linhas = text.split("\n");
  const corpos: string[] = [];
  const vistos = new Set<string>();
  const filtradas: string[] = [];
  for (const linha of linhas) {
    const limpa = linha.trim();
    if (limpa.startsWith("Ementa:")) {
      const corpo = limpa.slice("Ementa:".length).trim().replace(/\s+/g, " ");
      if (!corpo || vistos.has(corpo)) {
        continue;
      }
      vistos.add(corpo);
      corpos.push(corpo);
      filtradas.push(`Ementa: ${corpo}`);
      continue;
    }
    filtradas.push(linha);
  }
  let resultado = filtradas.join("\n");
  for (const corpo of [...corpos].sort((a, b) => b.length - a.length)) {
    resultado = tirarTrecho(resultado, corpo);
    resultado = tirarCopia(resultado, corpo);
  }
  return resultado;
}

function tirarTrecho(texto: string, ementa: string): string {
  const saida: string[] = [];
  for (const linha of texto.split("\n")) {
    const limpa = linha.trim().replace(/\s+/g, " ");
    if (limpa.startsWith("Ementa:") || ehCampo(limpa) || limpa.length < 20 || !ementa.includes(limpa)) {
      saida.push(linha);
    }
  }
  return saida.join("\n");
}

function tirarCopia(texto: string, ementa: string): string {
  const palavras = ementa.split(/\s+/).filter(Boolean);
  if (palavras.length < 3) {
    return texto;
  }
  const padrao = new RegExp(palavras.map(escapeRegExp).join("\\s+"), "g");
  const saida: string[] = [];
  for (const linha of texto.split("\n")) {
    padrao.lastIndex = 0;
    if (linha.trim().startsWith("Ementa:") || !padrao.test(linha)) {
      saida.push(linha);
      continue;
    }
    padrao.lastIndex = 0;
    const resto = linha
      .replace(padrao, " ")
      .replace(/\s+/g, " ")
      .trim()
      .replace(/^[,;.:\-–—]+|[,;.:\-–—]+$/g, "");
    if (!resto) {
      if (!linha.trim()) {
        if (saida.length && saida[saida.length - 1] !== "") {
          saida.push("");
        }
      }
      continue;
    }
    saida.push(resto);
  }
  return saida.join("\n");
}

function escapeRegExp(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}
