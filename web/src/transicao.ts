import { flushSync } from "react-dom";

type Documento = Document & {
  startViewTransition?: (
    atualizar: (() => void) | { update: () => void; types?: string[] },
  ) => { finished: Promise<void>; skipTransition: () => void };
};

const TIPOS =
  typeof window !== "undefined" &&
  "ViewTransition" in window &&
  "types" in (window as unknown as { ViewTransition: { prototype: object } }).ViewTransition.prototype;

function reduzido(): boolean {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

/**
 * Troca a tela dentro de uma view transition. Uma troca nova, no meio da anterior,
 * pula a que estava em curso e parte do estado atual.
 */
export function comTransicao(atualizar: () => void, tipo?: string) {
  const documento = document as Documento;
  if (!documento.startViewTransition || reduzido() || document.visibilityState !== "visible") {
    atualizar();
    return;
  }
  const update = () => flushSync(atualizar);
  try {
    if (tipo && TIPOS) {
      documento.startViewTransition({ update, types: [tipo] });
    } else {
      documento.startViewTransition(update);
    }
  } catch {
    atualizar();
  }
}
