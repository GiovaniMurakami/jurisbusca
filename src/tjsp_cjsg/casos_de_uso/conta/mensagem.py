"""Texto e HTML do e-mail de confirmação e da senha nova."""

import html
import os

_FONTE = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"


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


def html_confirmacao(link: str) -> str:
    return _carta(
        "Confirme sua conta",
        "Abra o botão para confirmar o e-mail e entrar no JurisBusca.",
        "Confirmar e-mail",
        "O link vale por 24 horas. Se você não criou a conta, ignore esta mensagem.",
        link,
    )


def texto_senha(link: str) -> str:
    return (
        "Para escolher uma senha nova no JurisBusca, abra este endereço:\n"
        f"{link}\n\n"
        "O link vale por 1 hora. Se você não pediu a troca, ignore esta mensagem.\n"
    )


def html_senha(link: str) -> str:
    return _carta(
        "Escolha uma senha nova",
        "Abra o botão para definir outra senha no JurisBusca.",
        "Escolher nova senha",
        "O link vale por 1 hora. Se você não pediu a troca, ignore esta mensagem.",
        link,
    )


def texto_convite(titular: str, link: str) -> str:
    return (
        f"{titular} convidou você para o escritório no JurisBusca.\n\n"
        "Entre ou crie a conta com este e-mail e abra este endereço para aceitar:\n"
        f"{link}\n\n"
        "As mensagens passam a contar na franquia do escritório. O convite vale por 7 dias.\n"
    )


def html_convite(titular: str, link: str) -> str:
    return _carta(
        "Convite para o escritório",
        f"{titular} convidou você para pesquisar jurisprudência no JurisBusca, com o plano do escritório.",
        "Aceitar o convite",
        "Entre ou crie a conta com este e-mail. O convite vale por 7 dias.",
        link,
    )


def _carta(titulo: str, paragrafo: str, rotulo: str, prazo: str, link: str) -> str:
    endereco = html.escape(link, quote=True)
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(titulo)}</title>
</head>
<body style="margin:0;padding:0;background:#f5f5f7;">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;">{html.escape(paragrafo)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f5f5f7;">
<tr>
<td align="center" style="padding:40px 16px;">
<table role="presentation" width="480" cellpadding="0" cellspacing="0" style="width:100%;max-width:480px;background:#ffffff;border:1px solid #e8e8ed;border-radius:16px;">
<tr>
<td style="padding:32px 32px 0;font-family:{_FONTE};">
<p style="margin:0;font-size:15px;line-height:1.2;font-weight:600;letter-spacing:-0.02em;color:#1d1d1f;">JurisBusca</p>
</td>
</tr>
<tr>
<td style="padding:20px 32px 0;font-family:{_FONTE};">
<h1 style="margin:0;font-size:22px;line-height:1.3;font-weight:600;letter-spacing:-0.02em;color:#1d1d1f;">{html.escape(titulo)}</h1>
<p style="margin:12px 0 0;font-size:15px;line-height:1.5;color:#3a3a3c;">{html.escape(paragrafo)}</p>
</td>
</tr>
<tr>
<td style="padding:24px 32px;">
<table role="presentation" cellpadding="0" cellspacing="0">
<tr>
<td bgcolor="#007aff" style="border-radius:10px;">
<a href="{endereco}" style="display:inline-block;padding:12px 22px;font-family:{_FONTE};font-size:15px;line-height:1.2;font-weight:600;color:#ffffff;text-decoration:none;">{html.escape(rotulo)}</a>
</td>
</tr>
</table>
</td>
</tr>
<tr>
<td style="padding:0 32px 32px;font-family:{_FONTE};font-size:13px;line-height:1.5;color:#6e6e73;">
{html.escape(prazo)}
<br><br>
Se o botão não abrir, copie este endereço:
<br>
<a href="{endereco}" style="color:#007aff;word-break:break-all;">{endereco}</a>
</td>
</tr>
</table>
<p style="margin:16px 0 0;font-family:{_FONTE};font-size:12px;line-height:1.4;color:#86868b;">JurisBusca pesquisa jurisprudência publicada.</p>
</td>
</tr>
</table>
</body>
</html>
"""
