"""O contador do site, a origem do cadastro e os feedbacks enviados dentro da aplicação."""

from __future__ import annotations

import re
from urllib.parse import urlsplit

# Eventos que o site manda. O cadastro, a confirmação, o checkout e o pagamento a função já sabe.
EVENTOS = ("visita", "comecar", "entrar", "planos")

CANAIS = (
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
)

TIPOS_FEEDBACK = ("tribunal", "duvida", "problema", "sugestao")

# O contador do dia some depois de um ano.
GUARDA_EVENTO = 400 * 24 * 60 * 60

_SLUG = re.compile(r"[^a-z0-9._:/-]+")


def _curto(valor: object, limite: int = 80) -> str:
    if not isinstance(valor, str):
        return ""
    limpo = _SLUG.sub("-", valor.strip().lower()).strip("-")
    return limpo[:limite]


def _host_referrer(valor: object) -> str:
    if not isinstance(valor, str) or not valor.strip():
        return ""
    bruto = valor.strip()
    partes = urlsplit(bruto if "://" in bruto else f"https://{bruto}")
    host = (partes.hostname or "").lower().strip(".")
    if not host or host.endswith("jurisbusca.com.br"):
        return ""
    caminho = partes.path.rstrip("/")
    resumo = f"{host}{caminho}" if caminho and caminho != "/" else host
    return _curto(resumo, 120)


def canal_da_origem(utm_source: str, utm_medium: str, referrer: str) -> str:
    """Classifica o canal a partir da UTM ou do site de referência."""
    if utm_medium in {"email", "e-mail", "newsletter"} or utm_source in {"email", "e-mail", "newsletter", "prospeccao"}:
        return "email"
    alvo = utm_source or referrer
    if not alvo:
        return "direto"
    regras = (
        (("google.", "google"), "google"),
        (("bing.", "bing"), "bing"),
        (("instagram", "ig"), "instagram"),
        (("facebook", "fb.com", "fb.me", "fb"), "facebook"),
        (("linkedin", "lnkd.in"), "linkedin"),
        (("whatsapp", "wa.me"), "whatsapp"),
        (("x.com", "twitter", "t.co"), "x"),
        (("youtube", "youtu.be"), "youtube"),
        (("chatgpt", "openai", "claude", "perplexity"), "chatgpt"),
        (("mail.google", "outlook.", "mail.yahoo"), "email"),
    )
    for termos, canal in regras:
        if any(termo == alvo or termo in alvo for termo in termos):
            return canal
    return utm_source if utm_source in CANAIS else "outro"


def limpar_origem(bruto: object) -> dict[str, str]:
    """Extrai só canal, UTMs e host de referência, sem query nem identificador pessoal."""
    if not isinstance(bruto, dict):
        return {}
    utm_source = _curto(bruto.get("utmSource") or bruto.get("utm_source"), 80)
    utm_medium = _curto(bruto.get("utmMedium") or bruto.get("utm_medium"), 80)
    utm_campaign = _curto(bruto.get("utmCampaign") or bruto.get("utm_campaign"), 120)
    referrer = _host_referrer(bruto.get("referrer"))
    informado = _curto(bruto.get("canal"), 40)
    canal = informado if informado in CANAIS and informado != "direto" else canal_da_origem(utm_source, utm_medium, referrer)
    origem = {"canal": canal}
    if utm_source:
        origem["utmSource"] = utm_source
    if utm_medium:
        origem["utmMedium"] = utm_medium
    if utm_campaign:
        origem["utmCampaign"] = utm_campaign
    if referrer:
        origem["referrer"] = referrer
    return origem
