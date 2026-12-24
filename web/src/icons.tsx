import { ReactNode } from "react";

const TRACOS: Record<string, ReactNode> = {
  mais: <path d="M12 5v14M5 12h14" />,
  menu: <path d="M4 7h16M4 12h16M4 17h16" />,
  som: (
    <>
      <path d="M4 10v4h3l4 3V7L7 10H4z" />
      <path d="M16 9.5a3.5 3.5 0 0 1 0 5" />
      <path d="M18.5 7a7 7 0 0 1 0 10" />
    </>
  ),
  mudo: (
    <>
      <path d="M4 10v4h3l4 3V7L7 10H4z" />
      <path d="M16 10l5 5M21 10l-5 5" />
    </>
  ),
  lixeira: (
    <>
      <path d="M4 7h16" />
      <path d="M9 7V5h6v2" />
      <path d="M7 7l1 13h8l1-13" />
    </>
  ),
  arquivo: (
    <>
      <path d="M3 8h18v11H3z" />
      <path d="M2 8l2.5-3h15L22 8" />
      <path d="M10 12h4" />
    </>
  ),
  restaurar: (
    <>
      <path d="M3 8h18v11H3z" />
      <path d="M2 8l2.5-3h15L22 8" />
      <path d="M12 16V10" />
      <path d="M9 12l3-3 3 3" />
    </>
  ),
  compartilhar: (
    <>
      <circle cx="6" cy="12" r="2" />
      <circle cx="17" cy="7" r="2" />
      <circle cx="17" cy="17" r="2" />
      <path d="M8 11.2 15 8.2" />
      <path d="M8 12.8 15 15.8" />
    </>
  ),
  clipe: <path d="M20 11.5 11.2 20.3a5.2 5.2 0 0 1-7.4-7.4l8.5-8.5a3.4 3.4 0 0 1 4.8 4.8l-8.6 8.6a1.7 1.7 0 0 1-2.4-2.4l7.6-7.6" />,
  enviar: (
    <>
      <path d="M12 19V6" />
      <path d="M6 11l6-6 6 6" />
    </>
  ),
  microfone: (
    <>
      <path d="M12 14a3 3 0 0 0 3-3V6a3 3 0 0 0-6 0v5a3 3 0 0 0 3 3z" />
      <path d="M18 11a6 6 0 0 1-12 0" />
      <path d="M12 17v3" />
    </>
  ),
  sair: (
    <>
      <path d="M10 6H6v12h4" />
      <path d="M10 12h9" />
      <path d="M16 8l4 4-4 4" />
    </>
  ),
  busca: (
    <>
      <circle cx="11" cy="11" r="6" />
      <path d="M16 16l4 4" />
    </>
  ),
  mensagem: <path d="M5 6h14v9H9l-4 3V6z" />,
  externo: (
    <>
      <path d="M10 6H6v12h12v-4" />
      <path d="M13 11l6-6" />
      <path d="M14 5h5v5" />
    </>
  ),
  cadeado: (
    <>
      <rect x="6" y="11" width="12" height="8" rx="2" />
      <path d="M8 11V8a4 4 0 0 1 8 0v3" />
    </>
  ),
  documento: (
    <>
      <path d="M7 4h7l4 4v12H7V4z" />
      <path d="M14 4v4h4" />
    </>
  ),
  seta: (
    <>
      <path d="M5 12h14" />
      <path d="M13 6l6 6-6 6" />
    </>
  ),
  pessoa: (
    <>
      <circle cx="12" cy="8" r="3" />
      <path d="M5.5 19c1.2-2.8 3.2-4 6.5-4s5.3 1.2 6.5 4" />
    </>
  ),
  entrada: (
    <>
      <path d="M14 6h4v12h-4" />
      <path d="M5 12h9" />
      <path d="M11 8l4 4-4 4" />
    </>
  ),
  casa: (
    <>
      <path d="M4 11 12 4l8 7" />
      <path d="M7 10v9h10v-9" />
    </>
  ),
  check: <path d="M5 12.5 9.5 17 19 7" />,
  fechar: <path d="M6 6l12 12M18 6 6 18" />,
  direita: <path d="M9 6l6 6-6 6" />,
  esquerda: <path d="M15 6l-6 6 6 6" />,
  sol: (
    <>
      <circle cx="12" cy="12" r="4" />
      <path d="M12 2.5v2.5M12 19v2.5M2.5 12H5M19 12h2.5M5.1 5.1l1.8 1.8M17.1 17.1l1.8 1.8M18.9 5.1l-1.8 1.8M6.9 17.1l-1.8 1.8" />
    </>
  ),
  lua: <path d="M16.5 3.5a8.5 8.5 0 1 0 4 14.2A7 7 0 0 1 16.5 3.5z" />,
  copiar: (
    <>
      <rect x="8" y="8" width="11" height="11" rx="2" />
      <path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2" />
    </>
  ),
  instagram: (
    <>
      <rect x="3.5" y="3.5" width="17" height="17" rx="5" />
      <circle cx="12" cy="12" r="4" />
      <path d="M17.2 6.8h.01" />
    </>
  ),
  baixar: (
    <>
      <path d="M12 4v11M7 10.5l5 5 5-5" />
      <path d="M5 19.5h14" />
    </>
  ),
  presente: (
    <>
      <rect x="4" y="9" width="16" height="11" rx="1.5" />
      <path d="M3.5 9h17M12 9v11" />
      <path d="M12 9c-1.5-3.5-5.5-4-5.5-1.5S10 9 12 9zM12 9c1.5-3.5 5.5-4 5.5-1.5S14 9 12 9z" />
    </>
  ),
};

export function Icon({ nome }: { nome: keyof typeof TRACOS }) {
  return (
    <svg className="icone-svg" viewBox="0 0 24 24" aria-hidden="true">
      {TRACOS[nome]}
    </svg>
  );
}
