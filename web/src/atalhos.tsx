import { useEffect, useRef } from "react";
import { Kbd } from "@/components/kbd";

export { Kbd };

export const MAC =
  typeof navigator !== "undefined" && /Mac|iPhone|iPad|iPod/.test(navigator.platform || navigator.userAgent);

const NOMES: Record<string, [string, string]> = {
  mod: ["⌘", "Ctrl"],
  shift: ["⇧", "Shift"],
  alt: ["⌥", "Alt"],
  enter: ["↵", "Enter"],
  esc: ["Esc", "Esc"],
};

export function partes(combo: string): string[] {
  return combo.split("+").map((parte) => {
    const nome = NOMES[parte];
    if (nome) {
      return MAC ? nome[0] : nome[1];
    }
    return parte.length === 1 ? parte.toUpperCase() : parte;
  });
}

/** O valor de aria-keyshortcuts, como Control+Shift+O. */
export function ariaAtalho(combo: string): string {
  return combo
    .split("+")
    .map((parte) => {
      if (parte === "mod") {
        return MAC ? "Meta" : "Control";
      }
      if (parte === "shift") {
        return "Shift";
      }
      if (parte === "alt") {
        return "Alt";
      }
      return parte.length === 1 ? parte.toUpperCase() : parte;
    })
    .join("+");
}

export function bate(event: KeyboardEvent, combo: string): boolean {
  const teclas = combo.split("+");
  const tecla = teclas[teclas.length - 1];
  const mod = teclas.includes("mod");
  if (mod !== (MAC ? event.metaKey : event.ctrlKey)) {
    return false;
  }
  if (teclas.includes("shift") !== event.shiftKey || teclas.includes("alt") !== event.altKey) {
    return false;
  }
  if (!mod && (event.metaKey || event.ctrlKey)) {
    return false;
  }
  return event.key.toLowerCase() === tecla.toLowerCase();
}

export function emCampo(alvo: EventTarget | null): boolean {
  if (!(alvo instanceof HTMLElement)) {
    return false;
  }
  return alvo.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(alvo.tagName);
}

type Mapa = Record<string, (event: KeyboardEvent) => void | boolean>;

/**
 * Atalhos da janela. Uma tecla solta, sem modificador, não dispara dentro de um campo.
 * Uma ação que devolve false deixa a tecla para o navegador.
 */
export function useAtalhos(mapa: Mapa, ativo = true) {
  const atual = useRef(mapa);
  atual.current = mapa;
  useEffect(() => {
    if (!ativo) {
      return;
    }
    const ouvir = (event: KeyboardEvent) => {
      if (event.defaultPrevented || event.isComposing) {
        return;
      }
      for (const [combo, fazer] of Object.entries(atual.current)) {
        if (!bate(event, combo)) {
          continue;
        }
        if (!combo.includes("mod") && emCampo(event.target)) {
          return;
        }
        if (fazer(event) !== false) {
          event.preventDefault();
        }
        return;
      }
    };
    window.addEventListener("keydown", ouvir);
    return () => window.removeEventListener("keydown", ouvir);
  }, [ativo]);
}

export function Atalho({ combo, className }: { combo: string; className?: string }) {
  return (
    <span className={className ? `atalho-dica ${className}` : "atalho-dica"} aria-hidden="true">
      <Kbd keys={partes(combo)} />
    </span>
  );
}
