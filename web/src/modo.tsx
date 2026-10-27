import { useEffect, useState } from "react";
import { Icon } from "./icons";

const CHAVE = "jurisbusca-tema";
const ANTERIOR = "assessor-tema";
const EVENTO = "jurisbusca-tema";

export type Tema = "claro" | "escuro";

export function temaGuardado(): Tema | null {
  try {
    const valor = localStorage.getItem(CHAVE) ?? localStorage.getItem(ANTERIOR);
    if (valor === "claro" || valor === "escuro") {
      if (localStorage.getItem(CHAVE) !== valor) {
        localStorage.setItem(CHAVE, valor);
      }
      return valor;
    }
    return null;
  } catch {
    return null;
  }
}

export function temaAtual(): Tema {
  return document.documentElement.dataset.tema === "escuro" ? "escuro" : "claro";
}

export function aplicarTema(tema: Tema, gravar: boolean) {
  document.documentElement.dataset.tema = tema;
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", tema === "escuro" ? "#1c1c1e" : "#f5f5f7");
  if (gravar) {
    try {
      localStorage.setItem(CHAVE, tema);
    } catch {
      // A página segue no modo escolhido nesta visita.
    }
  }
  window.dispatchEvent(new Event(EVENTO));
}

/** Esquece a escolha e volta a acompanhar o sistema. */
export function seguirSistema() {
  try {
    localStorage.removeItem(CHAVE);
    localStorage.removeItem(ANTERIOR);
  } catch {
    // Sem armazenamento, a escolha já durava só esta visita.
  }
  aplicarTema(window.matchMedia("(prefers-color-scheme: dark)").matches ? "escuro" : "claro", false);
}

export function alternarTema(): Tema {
  const seguinte: Tema = temaAtual() === "escuro" ? "claro" : "escuro";
  aplicarTema(seguinte, true);
  return seguinte;
}

export function acompanharSistema(): () => void {
  const midia = window.matchMedia("(prefers-color-scheme: dark)");
  const aplicar = () => {
    if (temaGuardado()) {
      return;
    }
    aplicarTema(midia.matches ? "escuro" : "claro", false);
  };
  midia.addEventListener("change", aplicar);
  return () => midia.removeEventListener("change", aplicar);
}

function ouvirTema(aoMudar: (tema: Tema) => void): () => void {
  const atualizar = () => aoMudar(temaAtual());
  window.addEventListener(EVENTO, atualizar);
  return () => window.removeEventListener(EVENTO, atualizar);
}

export function BotaoTema() {
  const [tema, setTema] = useState<Tema>(temaAtual);
  useEffect(() => ouvirTema(setTema), []);
  const escuro = tema === "escuro";

  return (
    <button
      type="button"
      className="tema"
      aria-pressed={escuro}
      aria-label={escuro ? "Modo claro" : "Modo escuro"}
      onClick={() => setTema(alternarTema())}
    >
      <Icon nome={escuro ? "sol" : "lua"} />
    </button>
  );
}
