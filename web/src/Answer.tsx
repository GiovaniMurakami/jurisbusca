import { Fragment, ReactNode } from "react";
import { acoesDaResposta, ehCampo, ehFechamento, fraseDoPasso, paginaDaConsulta, partirDestaque, partirResposta, podeVerMais, prepararResposta, termosDaConsulta, urlDeCampo, type RecortePedido } from "./formatAnswer";
import { Icon } from "./icons";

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

export function Answer({
  text,
  onRecorte,
}: {
  text: string;
  onRecorte?: (texto: string, recorte?: RecortePedido) => void;
}) {
  const preparado = comQuebras(semEmentaRepetida(prepararResposta(text)));
  const partes = partirResposta(preparado);
  const termos = termosDaConsulta(preparado);
  const acoes = onRecorte ? acoesDaResposta(preparado) : [];
  const ampla = /a busca é ampla/i.test(preparado);
  const visiveis = ampla ? partes.decisoes.slice(0, 1) : partes.decisoes;
  const ocultas = ampla ? partes.decisoes.slice(1) : [];
  return (
    <article>
      {partes.antes ? <Trecho text={partes.antes} termos={termos} onRecorte={onRecorte} /> : null}
      {ampla && partes.depois ? <Trecho text={partes.depois} termos={termos} onRecorte={onRecorte} /> : null}
      {visiveis.map((decisao, index) => (
        <Trecho text={decisao} termos={termos} key={`decisao-${index}`} />
      ))}
      {ocultas.length ? (
        <details className="amostra">
          <summary>
            {ocultas.length === 1 ? "Outra decisão da amostra" : `Outras ${ocultas.length} decisões da amostra`}
          </summary>
          {ocultas.map((decisao, index) => (
            <Trecho text={decisao} termos={termos} key={`oculta-${index}`} />
          ))}
        </details>
      ) : null}
      {!ampla && partes.depois ? <Trecho text={partes.depois} termos={termos} onRecorte={onRecorte} /> : null}
      {acoes.length ? (
        <p className="mais">
          {acoes.map((acao) => (
            <button type="button" key={acao.frase} onClick={() => onRecorte?.(acao.frase, acao.recorte)}>
              {acao.rotulo}
            </button>
          ))}
        </p>
      ) : null}
      {onRecorte && (partes.decisoes.length || podeVerMais(preparado)) ? (
        <p className="mais">
          {partes.decisoes.length ? (
            <button type="button" onClick={() => onRecorte("Repetir a consulta", { repetir: true })}>
              Repetir consulta
            </button>
          ) : null}
          {podeVerMais(preparado) ? (
            <button
              type="button"
              onClick={() => onRecorte("próxima página", { pagina: paginaDaConsulta(preparado) + 1 })}
            >
              Ver mais
            </button>
          ) : null}
        </p>
      ) : null}
    </article>
  );
}

function Trecho({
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

function Ementa({ texto, termos }: { texto: string; termos: string[] }) {
  const limpo = texto.replace(/\s+/g, " ").trim();
  const partes = partirDestaque(limpo, termos);
  return (
    <blockquote className="ementa">
      <span className="rotulo">Ementa</span>
      {partes.map((parte, index) => (
        parte.destaque ? <mark key={index}>{parte.texto}</mark> : <Fragment key={index}>{inline(parte.texto)}</Fragment>
      ))}
    </blockquote>
  );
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

function comQuebras(text: string): string {
  return text
    .split("\n")
    .map((linha) => (linha.trim().startsWith("Ementa:") || pareceEmentaNumerada(linha) ? linha : quebrarEnumeracao(linha)))
    .join("\n");
}

function quebrarEnumeracao(linha: string): string {
  return linha.replace(/\s+(?=\d{1,2}\.\s+(?:\*\*)?[A-Za-zÁÉÍÓÚÂÊÔÃÕÇ])/g, "\n");
}

function pareceEmentaNumerada(linha: string): boolean {
  return /CASO EM EXAME|QUESTÕES EM DISCUSSÃO|RAZÕES DE DECIDIR|DISPOSITIVO E TESE|DISPOSITIVOS RELEVANTES|JURISPRUDÊNCIA RELEVANTE/.test(linha);
}

function pareceCorpo(line: string): boolean {
  return /^\d+\.\s+\S/.test(line) && line.length > 80;
}

function linhaLonga(line: string): boolean {
  return line.replace(/\s+/g, " ").trim().length > 480;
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

function inline(text: string): ReactNode[] {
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
