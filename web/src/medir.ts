import { baseDaApi } from "./api";

/** Só o site de produção conta. Homologação, o painel e a máquina local não entram no funil. */
const PRODUCAO = new Set(["jurisbusca.com.br", "www.jurisbusca.com.br"]);

const CANAIS: [RegExp, string][] = [
  [/google\./, "google"],
  [/bing\.com/, "bing"],
  [/instagram\.com/, "instagram"],
  [/facebook\.com|fb\.com|fb\.me/, "facebook"],
  [/linkedin\.com|lnkd\.in/, "linkedin"],
  [/whatsapp\.com|wa\.me/, "whatsapp"],
  [/(^|\.)x\.com|twitter\.com|t\.co$/, "x"],
  [/youtube\.com|youtu\.be/, "youtube"],
  [/chatgpt\.com|openai\.com/, "chatgpt"],
];

export type Evento = "visita" | "comecar" | "entrar" | "planos";

let canal: string | null = null;

function canalDaVisita(): string {
  if (canal) {
    return canal;
  }
  const utm = new URLSearchParams(window.location.search).get("utm_source")?.toLowerCase() ?? "";
  const origem = utm || (document.referrer ? new URL(document.referrer).hostname : "");
  if (!origem || origem.endsWith("jurisbusca.com.br")) {
    canal = "direto";
  } else {
    canal = CANAIS.find(([padrao]) => padrao.test(origem))?.[1] ?? (utm && CANAIS.some(([, nome]) => nome === utm) ? utm : "outro");
  }
  return canal;
}

/** Soma um evento no contador do dia. Não manda cookie, e a função não guarda IP nem quem visitou. */
export function medir(evento: Evento): void {
  if (typeof window === "undefined" || !PRODUCAO.has(window.location.hostname)) {
    return;
  }
  void fetch(`${baseDaApi()}/eventos`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ evento, canal: canalDaVisita() }),
    credentials: "omit",
    keepalive: true,
  }).catch(() => undefined);
}
