import type { ReactNode } from "react";
import { ehCampo, ehFechamento, fraseDoPasso, urlDeCampo, type RecortePedido } from "../formatAnswer";
import { Ementa } from "./Ementa";
import { DecisionLink, decisaoUrl, inline } from "./inline";

export function Trecho({
  text,
  termos,
  onRecorte,
}: {
  text: string;
  termos: string[];
  onRecorte?: (texto: string, recorte?: RecortePedido) => void;
}) {
  const blocks: ReactNode[] = [];
  let paragraph: string[] = [];
  let list: string[] = [];
  let numerada = false;

  function flushParagraph() {
    if (paragraph.length === 0) {
      return;
    }
    const value = paragraph.join(" ");
    blocks.push(<p key={blocks.length}>{inline(value)}</p>);
    paragraph = [];
  }

  function flushList() {
    if (list.length === 0) {
      return;
    }
    const Tag = numerada ? "ol" : "ul";
    blocks.push(
      <Tag key={blocks.length}>
        {list.map((item, index) => {
          const frase = onRecorte ? fraseDoPasso(item) : null;
          return (
            <li key={index}>
              {frase ? (
                <button type="button" className="recorte" onClick={() => onRecorte?.(frase)}>
                  {inline(item)}
                </button>
              ) : (
                inline(item)
              )}
            </li>
          );
        })}
      </Tag>,
    );
    list = [];
    numerada = false;
  }

  function abrirLista(ordenada: boolean) {
    if (list.length > 0 && numerada !== ordenada) {
      flushList();
    }
    numerada = ordenada;
  }

  const lines = text.split("\n");
  let index = 0;
  while (index < lines.length) {
    const line = lines[index].trim();
    if (!line || /^[-–—_]{1,3}$/.test(line)) {
      flushParagraph();
      const seguinte = lines.slice(index + 1).find((item) => item.trim());
      const continuaLista = Boolean(
        list.length > 0 && numerada && seguinte && /^\d{1,2}\.\s+\S/.test(seguinte.trim()) && seguinte.trim().length < 220,
      );
      if (!continuaLista) {
        flushList();
      }
      index += 1;
      continue;
    }
    if (/^([-*_])\1{2,}$/.test(line)) {
      flushParagraph();
      flushList();
      index += 1;
      continue;
    }
    const heading = line.match(/^#{1,3}\s+(.+)$/);
    const titulo = line.match(/^\*\*([^*]+)\*\*$/);
    const passos = /^próximos passos$/i.test(line.replace(/\*\*/g, "").trim());
    if (heading || titulo || passos) {
      flushParagraph();
      flushList();
      const rotulo = passos ? "Próximos passos" : (heading ?? titulo)![1];
      blocks.push(<h2 key={blocks.length}>{inline(rotulo)}</h2>);
      index += 1;
      continue;
    }
    const item = line.match(/^[-*]\s+(.+)$/);
    if (item) {
      flushParagraph();
      abrirLista(false);
      list.push(item[1]);
      index += 1;
      continue;
    }
    if (ehCampo(line)) {
      flushParagraph();
      flushList();
      const url = urlDeCampo(line);
      const processo = /^(?:\d{1,2}\.\s*)?(?:n[úu]mero do processo|processo)\s*:/i.test(line.replace(/\*\*/g, ""));
      blocks.push(
        <p className={processo ? "campo processo" : "campo"} key={blocks.length}>
          {url ? (
            <>
              Link:
              <DecisionLink href={url} />
            </>
          ) : (
            inline(line)
          )}
        </p>,
      );
      index += 1;
      continue;
    }
    const passo = line.match(/^\d{1,2}\.\s+(.+)$/);
    if (passo && !pareceEmentaNumerada(line) && line.length < 220) {
      flushParagraph();
      abrirLista(true);
      list.push(passo[1]);
      index += 1;
      continue;
    }
    flushList();
    const endereco = line.match(/^(?:link:\s*)?(https:\/\/\S+)$/i);
    if (endereco && decisaoUrl(endereco[1])) {
      flushParagraph();
      flushList();
      blocks.push(
        <p className="campo" key={blocks.length}>
          <DecisionLink href={endereco[1]} />
        </p>,
      );
      index += 1;
      continue;
    }
    if (line.startsWith("Ementa:")) {
      flushParagraph();
      const partes = [line.slice("Ementa:".length).trim()];
      index += 1;
      while (index < lines.length && segueEmenta(lines[index].trim())) {
        partes.push(lines[index].trim());
        index += 1;
      }
      const texto = partes.filter(Boolean).join(" ");
      if (texto) {
        blocks.push(<Ementa key={blocks.length} texto={texto} termos={termos} />);
      }
      if (texto.length < 200) {
        const corpo = lerCorpoSolto(lines, index);
        if (corpo) {
          blocks.push(<Ementa key={blocks.length} texto={corpo.texto} termos={termos} />);
          index = corpo.proximo;
        }
      }
      continue;
    }
    if (pareceCorpo(line) && linhaLonga(line)) {
      flushParagraph();
      const partes = [line];
      index += 1;
      while (index < lines.length && segueEmenta(lines[index].trim())) {
        partes.push(lines[index].trim());
        index += 1;
      }
      blocks.push(<Ementa key={blocks.length} texto={partes.join(" ")} termos={termos} />);
      continue;
    }
    paragraph.push(line);
    index += 1;
  }
  flushParagraph();
  flushList();

  return <>{blocks}</>;
}

function segueEmenta(line: string): boolean {
  if (!line || line.startsWith("Ementa:") || ehCampo(line) || ehFechamento(line)) {
    return false;
  }
  if (/^#{1,3}\s+/.test(line) || /^[-*]\s+/.test(line)) {
    return false;
  }
  if (/^(?:link:\s*)?https:\/\/\S+$/i.test(line)) {
    return false;
  }
  if (/^\d+\.\s+Número do Processo\b/i.test(line)) {
    return false;
  }
  return true;
}

function lerCorpoSolto(lines: string[], inicio: number): { texto: string; proximo: number } | null {
  if (inicio >= lines.length || !lines[inicio].trim() || !pareceCorpo(lines[inicio].trim())) {
    return null;
  }
  let cursor = inicio;
  const partes = [lines[cursor].trim()];
  cursor += 1;
  while (cursor < lines.length && segueEmenta(lines[cursor].trim())) {
    partes.push(lines[cursor].trim());
    cursor += 1;
  }
  const texto = partes.join(" ");
  if (texto.length <= 200) {
    return null;
  }
  return { texto, proximo: cursor };
}

export function pareceEmentaNumerada(linha: string): boolean {
  return /CASO EM EXAME|QUESTÕES EM DISCUSSÃO|RAZÕES DE DECIDIR|DISPOSITIVO E TESE|DISPOSITIVOS RELEVANTES|JURISPRUDÊNCIA RELEVANTE/.test(linha);
}

function pareceCorpo(line: string): boolean {
  return /^\d+\.\s+\S/.test(line) && line.length > 80;
}

function linhaLonga(line: string): boolean {
  return line.replace(/\s+/g, " ").trim().length > 480;
}
