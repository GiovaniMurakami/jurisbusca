import { Fragment, ReactNode } from "react";
import { Icon } from "./icons";

const INLINE =
  /\*\*(.+?)\*\*|\[([^\]]+)\]\((https:\/\/[^)\s]+)\)|(https:\/\/(?:[a-z0-9-]+\.)+jus\.br\/[^\s)>\]]+)|\*(.+?)\*/g;

export function openDecision(url: string): string {
  try {
    const parsed = new URL(url);
    const arquivo = parsed.hostname.endsWith(".jus.br") && parsed.pathname.endsWith("/cjsg/getArquivo.do");
    if (!arquivo || !parsed.searchParams.get("cdAcordao")) {
      return url;
    }
    if (!parsed.searchParams.get("cdForo")) {
      parsed.searchParams.set("cdForo", "0");
    }
    parsed.searchParams.set("casChecked", "true");
    return parsed.toString();
  } catch {
    return url;
  }
}

export function Answer({ text }: { text: string }) {
  const blocks: ReactNode[] = [];
  text = semEmentaRepetida(text);
  let paragraph: string[] = [];
  let list: string[] = [];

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
    blocks.push(
      <ul key={blocks.length}>
        {list.map((item, index) => (
          <li key={index}>{inline(item)}</li>
        ))}
      </ul>,
    );
    list = [];
  }

  for (const raw of text.split("\n")) {
    const line = raw.trim();
    if (!line) {
      flushParagraph();
      flushList();
      continue;
    }
    const heading = line.match(/^#{1,3}\s+(.+)$/);
    if (heading) {
      flushParagraph();
      flushList();
      blocks.push(<h2 key={blocks.length}>{inline(heading[1])}</h2>);
      continue;
    }
    const item = line.match(/^[-*]\s+(.+)$/);
    if (item) {
      flushParagraph();
      list.push(item[1]);
      continue;
    }
    flushList();
    const endereco = line.match(/^(?:link:\s*)?(https:\/\/\S+)$/i);
    if (endereco && decisaoUrl(endereco[1])) {
      flushParagraph();
      blocks.push(
        <p key={blocks.length}>
          <DecisionLink href={endereco[1]} />
        </p>,
      );
      continue;
    }
    if (line.startsWith("Ementa:")) {
      flushParagraph();
      blocks.push(<Ementa key={blocks.length} texto={line.slice("Ementa:".length).trim()} />);
      continue;
    }
    paragraph.push(line);
  }
  flushParagraph();
  flushList();

  return <article>{blocks}</article>;
}

function Ementa({ texto }: { texto: string }) {
  const previa = previaDaEmenta(texto);
  if (!previa) {
    return (
      <blockquote>
        <span className="rotulo">Ementa</span>
        {inline(texto)}
      </blockquote>
    );
  }
  return (
    <details className="ementa">
      <summary>
        <span className="ementa-topo">
          <span className="rotulo">Ementa</span>
          <span className="mostrar">
            Mostrar
            <Icon nome="seta" />
          </span>
          <span className="recolher">
            Recolher
            <Icon nome="seta" />
          </span>
        </span>
        <span className="recorte">{previa}</span>
      </summary>
      <div className="corpo">{inline(texto)}</div>
    </details>
  );
}

function previaDaEmenta(texto: string): string | null {
  const limpo = texto.replace(/\s+/g, " ").trim();
  if (limpo.length <= 160) {
    return null;
  }
  const corte = limpo.slice(0, 140);
  const espaco = corte.lastIndexOf(" ");
  const base = (espaco > 80 ? corte.slice(0, espaco) : corte).replace(/[ ,;:]+$/, "");
  return `${base}…`;
}

function DecisionLink({ href }: { href: string }) {
  return (
    <a className="atalho" href={openDecision(href)} target="_blank" rel="noreferrer">
      Abrir acórdão
      <Icon nome="externo" />
    </a>
  );
}

function decisaoUrl(value: string): boolean {
  return /https:\/\/(?:[a-z0-9-]+\.)+jus\.br\//.test(value);
}

function semEmentaRepetida(text: string): string {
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
    resultado = tirarCopia(resultado, corpo);
  }
  return resultado;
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

function inline(text: string): ReactNode[] {
  const nodes: ReactNode[] = [];
  let cursor = 0;
  for (const match of text.matchAll(INLINE)) {
    const start = match.index ?? 0;
    if (start > cursor) {
      nodes.push(text.slice(cursor, start));
    }
    if (match[1]) {
      nodes.push(<strong key={start}>{match[1]}</strong>);
    } else if (match[2] && match[3]) {
      const href = openDecision(match[3]);
      const label = decisaoUrl(match[2]) ? "Abrir acórdão" : match[2];
      nodes.push(
        <a key={start} className="atalho" href={href} target="_blank" rel="noreferrer">
          {label}
          <Icon nome="externo" />
        </a>,
      );
    } else if (match[4]) {
      nodes.push(<DecisionLink key={start} href={match[4]} />);
    } else if (match[5]) {
      nodes.push(<em key={start}>{match[5]}</em>);
    }
    cursor = start + match[0].length;
  }
  if (cursor < text.length) {
    nodes.push(text.slice(cursor));
  }
  return nodes.map((node, index) => <Fragment key={index}>{node}</Fragment>);
}
