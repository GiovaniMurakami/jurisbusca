"""O painel do funil: quem lê, o que o site conta e de onde a visita veio."""

import os

ADMINS = frozenset({"giovani.murakami07@gmail.com", "marcelobbernardi@hotmail.com"})

# Eventos que o site manda. O cadastro, a confirmação, o checkout e o pagamento a função já sabe.
EVENTOS = ("visita", "comecar", "entrar", "planos")

CANAIS = ("direto", "google", "bing", "instagram", "facebook", "linkedin", "whatsapp", "x", "youtube", "chatgpt", "outro")

# O contador do dia some depois de um ano.
GUARDA_EVENTO = 400 * 24 * 60 * 60

PERIODOS = (7, 30, 90)


def administradores() -> frozenset[str]:
    extra = {item.strip().lower() for item in os.environ.get("PAINEL_ADMINS", "").split(",") if item.strip()}
    return ADMINS | extra


def pode_ver(email: str | None) -> bool:
    return bool(email) and str(email).strip().lower() in administradores()
