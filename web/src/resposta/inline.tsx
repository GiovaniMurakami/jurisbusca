import { Fragment, ReactNode } from "react";
import { Icon } from "../icons";

const INLINE =
  /`([^`\n]+)`|\*\*(.+?)\*\*|\[([^\]]+)\]\((https:\/\/[^)\s]+)\)|(https:\/\/(?:[a-z0-9-]+\.)+jus\.br\/[^\s)>\]]+)|\*(.+?)\*/g;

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

export function DecisionLink({ href }: { href: string }) {
  return (
    <a className="atalho" href={openDecision(href)} target="_blank" rel="noreferrer">
      Abrir acórdão
      <Icon nome="externo" />
    </a>
  );
}

export function decisaoUrl(value: string): boolean {
  return /https:\/\/(?:[a-z0-9-]+\.)+jus\.br\//.test(value);
}

export function inline(text: string): ReactNode[] {
  const nodes: ReactNode[] = [];
  let cursor = 0;
  for (const match of text.matchAll(INLINE)) {
    const start = match.index ?? 0;
    if (start > cursor) {
      nodes.push(text.slice(cursor, start));
    }
    if (match[1]) {
      nodes.push(match[1]);
    } else if (match[2]) {
      nodes.push(<strong key={start}>{match[2]}</strong>);
    } else if (match[3] && match[4]) {
      const href = openDecision(match[4]);
      const label = decisaoUrl(match[3]) ? "Abrir acórdão" : match[3];
      nodes.push(
        <a key={start} className="atalho" href={href} target="_blank" rel="noreferrer">
          {label}
          <Icon nome="externo" />
        </a>,
      );
    } else if (match[5]) {
      nodes.push(<DecisionLink key={start} href={match[5]} />);
    } else if (match[6]) {
      nodes.push(<em key={start}>{match[6]}</em>);
    }
    cursor = start + match[0].length;
  }
  if (cursor < text.length) {
    nodes.push(text.slice(cursor));
  }
  return nodes.map((node, index) => <Fragment key={index}>{node}</Fragment>);
}
