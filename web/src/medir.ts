import { baseDaApi } from "./api";

/** Só o site de produção conta. Homologação, o painel e a máquina local não entram no funil. */
const PRODUCAO = new Set(["jurisbusca.com.br", "www.jurisbusca.com.br"]);
const CHAVE_ORIGEM = "jurisbusca-origem";

const CANAIS: [RegExp, string][] = [
  [/^(email|e-mail|newsletter|prospeccao)$|mail\.google\.|outlook\.|mail\.yahoo\./, "email"],
  [/google\./, "google"],
  [/bing\.com/, "bing"],
  [/instagram\.com|^ig$/, "instagram"],
  [/facebook\.com|fb\.com|fb\.me|^fb$/, "facebook"],
  [/linkedin\.com|lnkd\.in/, "linkedin"],
  [/whatsapp\.com|wa\.me/, "whatsapp"],
  [/(^|\.)x\.com|twitter\.com|t\.co$/, "x"],
  [/youtube\.com|youtu\.be/, "youtube"],
  [/chatgpt\.com|openai\.com|claude\.ai|perplexity\.ai/, "chatgpt"],
];

const NOMES_DE_CANAL = new Set([
  "direto",
  "google",
  "bing",
  "instagram",
  "facebook",
  "linkedin",
  "whatsapp",
  "x",
  "youtube",
  "chatgpt",
  "email",
  "outro",
]);

export type Evento = "visita" | "comecar" | "entrar" | "planos";

export type OrigemVisita = {
  canal: string;
  utmSource?: string;
  utmMedium?: string;
  utmCampaign?: string;
  referrer?: string;
};

function classificarCanal(utmSource: string, utmMedium: string, referrerHost: string): string {
  if (/^(email|e-mail|newsletter)$/.test(utmMedium)) {
    return "email";
  }
  const alvo = utmSource || referrerHost;
  if (!alvo || alvo.endsWith("jurisbusca.com.br")) {
    return "direto";
  }
  const achado = CANAIS.find(([padrao]) => padrao.test(alvo))?.[1];
  if (achado) {
    return achado;
  }
  return utmSource && NOMES_DE_CANAL.has(utmSource) ? utmSource : "outro";
}

function lerGuardada(): OrigemVisita | null {
  try {
    const bruto = localStorage.getItem(CHAVE_ORIGEM);
    if (!bruto) {
      return null;
    }
    const lida = JSON.parse(bruto) as Partial<OrigemVisita>;
    return typeof lida.canal === "string" ? (lida as OrigemVisita) : null;
  } catch {
    return null;
  }
}

function salvarOrigem(origem: OrigemVisita): OrigemVisita {
  try {
    localStorage.setItem(CHAVE_ORIGEM, JSON.stringify(origem));
  } catch {
    /* localStorage pode estar bloqueado */
  }
  return origem;
}

/** Guarda a campanha (UTM) ou o site de referência na chegada, antes da navegação limpar a URL. */
export function capturarOrigem(): OrigemVisita {
  if (typeof window === "undefined") {
    return { canal: "direto" };
  }
  const params = new URLSearchParams(window.location.search);
  const utmSource = (params.get("utm_source") ?? "").trim().toLowerCase().slice(0, 80);
  const utmMedium = (params.get("utm_medium") ?? "").trim().toLowerCase().slice(0, 80);
  const utmCampaign = (params.get("utm_campaign") ?? "").trim().toLowerCase().slice(0, 120);
  let referrerHost = "";
  let referrerLimpo = "";
  if (document.referrer) {
    try {
      const url = new URL(document.referrer);
      if (!url.hostname.endsWith("jurisbusca.com.br")) {
        referrerHost = url.hostname.toLowerCase();
        const caminho = url.pathname && url.pathname !== "/" ? url.pathname.replace(/\/$/, "") : "";
        referrerLimpo = `${referrerHost}${caminho}`.slice(0, 120);
      }
    } catch {
      referrerHost = "";
    }
  }
  const temUtm = Boolean(utmSource || utmMedium || utmCampaign);
  const guardada = lerGuardada();
  if (temUtm) {
    const nova: OrigemVisita = {
      canal: classificarCanal(utmSource, utmMedium, referrerHost),
      ...(utmSource ? { utmSource } : {}),
      ...(utmMedium ? { utmMedium } : {}),
      ...(utmCampaign ? { utmCampaign } : {}),
      ...(referrerLimpo ? { referrer: referrerLimpo } : guardada?.referrer ? { referrer: guardada.referrer } : {}),
    };
    return salvarOrigem(nova);
  }
  if (guardada && guardada.canal !== "direto") {
    return guardada;
  }
  if (referrerHost) {
    return salvarOrigem({
      canal: classificarCanal("", "", referrerHost),
      referrer: referrerLimpo || referrerHost,
    });
  }
  return guardada ?? { canal: "direto" };
}

export function origemDoCadastro(): OrigemVisita {
  return capturarOrigem();
}

/** Soma um evento no contador do dia. Não manda cookie, e a função não guarda IP nem quem visitou. */
export function medir(evento: Evento): void {
  const origem = capturarOrigem();
  if (typeof window === "undefined" || !PRODUCAO.has(window.location.hostname)) {
    return;
  }
  void fetch(`${baseDaApi()}/eventos`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ evento, canal: origem.canal }),
    credentials: "omit",
    keepalive: true,
  }).catch(() => undefined);
}
