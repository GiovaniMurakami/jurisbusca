import { Fragment, ReactNode } from "react";
import { Icon } from "./icons";

const INLINE =
  /\*\*(.+?)\*\*|\[([^\]]+)\]\((https:\/\/[^)\s]+)\)|(https:\/\/esaj\.tjsp\.jus\.br\/cjsg\/getArquivo\.do\?[^\s)>\]]+)|\*(.+?)\*/g;

export function openDecision(url: string): string {
  try {
    const parsed = new URL(url);
    const arquivo = parsed.hostname === "esaj.tjsp.jus.br" && parsed.pathname.endsWith("/getArquivo.do");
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
    if (line.startsWith("Ementa:")) {
      flushParagraph();
      const ementa = line.slice("Ementa:".length).trim();
      blocks.push(
        <blockquote key={blocks.length}>
          <span className="rotulo">Ementa</span>
          {inline(ementa)}
        </blockquote>,
      );
      continue;
    }
    paragraph.push(line);
  }
  flushParagraph();
  flushList();

  return <article>{blocks}</article>;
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
      const label = match[2].includes("getArquivo.do") ? openDecision(match[2]) : match[2];
      nodes.push(
        <a key={start} href={href} target="_blank" rel="noreferrer">
          {label}
          <Icon nome="externo" />
        </a>,
      );
    } else if (match[4]) {
      const href = openDecision(match[4]);
      nodes.push(
        <a key={start} href={href} target="_blank" rel="noreferrer">
          {href}
          <Icon nome="externo" />
        </a>,
      );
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
