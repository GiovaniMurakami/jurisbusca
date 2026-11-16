/** Preferência de cookies de medição e publicidade. Necessários (sessão, tema, tribunal) não pedem aceite. */

export const CHAVE_COOKIES = "jurisbusca-cookies";
export const EVENTO_COOKIES = "jurisbusca-abrir-cookies";
export const ADSENSE_CLIENTE = "ca-pub-7785538630070819";

const PRODUCAO = new Set(["jurisbusca.com.br", "www.jurisbusca.com.br"]);

export type PreferenciaCookies = {
  medicao: boolean;
  publicidade: boolean;
  em: string;
};

declare global {
  interface Window {
    dataLayer?: unknown[];
    gtag?: (...args: unknown[]) => void;
  }
}

export function lerPreferencia(): PreferenciaCookies | null {
  try {
    const bruto = localStorage.getItem(CHAVE_COOKIES);
    if (!bruto) {
      return null;
    }
    const lido = JSON.parse(bruto) as Partial<PreferenciaCookies>;
    if (typeof lido.medicao !== "boolean" || typeof lido.publicidade !== "boolean") {
      return null;
    }
    return {
      medicao: lido.medicao,
      publicidade: lido.publicidade,
      em: typeof lido.em === "string" ? lido.em : "",
    };
  } catch {
    return null;
  }
}

export function gravarPreferencia(preferencia: Omit<PreferenciaCookies, "em">): PreferenciaCookies {
  const gravada: PreferenciaCookies = {
    medicao: preferencia.medicao,
    publicidade: preferencia.publicidade,
    em: new Date().toISOString(),
  };
  try {
    localStorage.setItem(CHAVE_COOKIES, JSON.stringify(gravada));
  } catch {
    /* localStorage pode estar bloqueado */
  }
  return gravada;
}

export function aplicarConsentimento(preferencia: PreferenciaCookies): void {
  const medicao = preferencia.medicao ? "granted" : "denied";
  const publicidade = preferencia.publicidade ? "granted" : "denied";
  window.gtag?.("consent", "update", {
    analytics_storage: medicao,
    ad_storage: publicidade,
    ad_user_data: publicidade,
    ad_personalization: publicidade,
  });
  if (preferencia.publicidade) {
    carregarAdSense();
  }
}

/** Injeta o AdSense uma vez, só em produção, depois do aceite de publicidade. */
export function carregarAdSense(): void {
  if (typeof window === "undefined" || !PRODUCAO.has(window.location.hostname)) {
    return;
  }
  const src = `https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=${ADSENSE_CLIENTE}`;
  if (document.querySelector(`script[src^="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js"]`)) {
    return;
  }
  const script = document.createElement("script");
  script.async = true;
  script.src = src;
  script.crossOrigin = "anonymous";
  document.head.appendChild(script);
}

export function abrirPreferenciasCookies(): void {
  window.dispatchEvent(new Event(EVENTO_COOKIES));
}

export function gravarEAplicar(preferencia: Omit<PreferenciaCookies, "em">): PreferenciaCookies {
  const gravada = gravarPreferencia(preferencia);
  aplicarConsentimento(gravada);
  return gravada;
}
