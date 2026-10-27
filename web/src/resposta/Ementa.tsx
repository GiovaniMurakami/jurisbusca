import { Fragment, useLayoutEffect, useRef } from "react";
import { partirDestaque } from "../formatAnswer";
import { inline } from "./inline";

const SUPORTA_HIGHLIGHT = typeof CSS !== "undefined" && "highlights" in CSS && typeof Highlight !== "undefined";

// Uma Highlight só, com as faixas de todas as ementas na tela. O texto da ementa fica sem <mark>.
const FAIXAS = new Map<object, Range[]>();

function publicarFaixas() {
  const todas = [...FAIXAS.values()].flat();
  if (todas.length) {
    CSS.highlights.set("jb-termos", new Highlight(...todas));
  } else {
    CSS.highlights.delete("jb-termos");
  }
}

export function Ementa({ texto, termos }: { texto: string; termos: string[] }) {
  const limpo = texto.replace(/\s+/g, " ").trim();
  const ref = useRef<HTMLQuoteElement>(null);
  const chaveTermos = termos.join("|");

  useLayoutEffect(() => {
    const raiz = ref.current;
    if (!SUPORTA_HIGHLIGHT || !raiz || !chaveTermos) {
      return;
    }
    const dono = {};
    const faixas: Range[] = [];
    const caminho = document.createTreeWalker(raiz, NodeFilter.SHOW_TEXT);
    for (let no = caminho.nextNode(); no; no = caminho.nextNode()) {
      if (no.parentElement?.closest(".rotulo")) {
        continue;
      }
      let cursor = 0;
      for (const parte of partirDestaque(no.textContent ?? "", chaveTermos.split("|"))) {
        if (parte.destaque) {
          const faixa = new Range();
          faixa.setStart(no, cursor);
          faixa.setEnd(no, cursor + parte.texto.length);
          faixas.push(faixa);
        }
        cursor += parte.texto.length;
      }
    }
    FAIXAS.set(dono, faixas);
    publicarFaixas();
    return () => {
      FAIXAS.delete(dono);
      publicarFaixas();
    };
  }, [limpo, chaveTermos]);

  if (SUPORTA_HIGHLIGHT) {
    return (
      <blockquote className="ementa" ref={ref}>
        <span className="rotulo">Ementa</span>
        {inline(limpo)}
      </blockquote>
    );
  }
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
