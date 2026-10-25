"""Texto do e-mail de confirmação e da senha nova."""

import os


def pagina(caminho: str, token: str) -> str:
    base = os.environ.get("SITE_URL", "http://127.0.0.1:5173").rstrip("/")
    return f"{base}{caminho}?token={token}"


def texto_confirmacao(link: str) -> str:
    return (
        "Confirme sua conta no JurisBusca.\n\n"
        "Abra este endereço para confirmar o e-mail:\n"
        f"{link}\n\n"
        "O link vale por 24 horas. Se você não criou a conta, ignore esta mensagem.\n"
    )


def texto_senha(link: str) -> str:
    return (
        "Para escolher uma senha nova no JurisBusca, abra este endereço:\n"
        f"{link}\n\n"
        "O link vale por 1 hora. Se você não pediu a troca, ignore esta mensagem.\n"
    )
