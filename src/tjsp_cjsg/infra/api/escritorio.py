"""Rotas do escritório: membros, convites e usuários. Só encaminham para os casos de uso."""

from __future__ import annotations

from tjsp_cjsg.composicao import casos
from tjsp_cjsg.dominio.erros import AuthError
from tjsp_cjsg.infra.api.http import responder


def inteiro(valor: object, padrao: int) -> int:
    if valor in (None, ""):
        return padrao
    try:
        return int(str(valor))
    except ValueError as exc:
        raise ValueError("Informe a quantidade de usuários em número.") from exc


def rotas_do_escritorio(email: str, method: str, path: str, body: dict) -> dict:
    if path == "/escritorio" and method == "GET":
        return _escritorio(email)
    if path == "/escritorio/convites" and method == "POST":
        casos.convidar_membro().executar(email, str(body.get("email") or ""))
        return _escritorio(email)
    if path == "/escritorio/membros" and method == "DELETE":
        casos.remover_membro().executar(email, str(body.get("email") or ""))
        return _escritorio(email)
    if path == "/escritorio/convite/aceitar" and method == "POST":
        return responder(200, casos.aceitar_convite().executar(email, str(body.get("token") or "")))
    if path == "/escritorio/sair" and method == "POST":
        casos.sair_do_escritorio().executar(email)
        return responder(204, "")
    if path == "/escritorio/usuarios" and method == "POST":
        assinatura = casos.alterar_usuarios().executar(email, inteiro(body.get("usuarios"), 0))
        return responder(200, {"assinatura": assinatura, "escritorio": casos.ler_escritorio().executar(email)})
    raise AuthError("Caminho não encontrado.", 404)


def _escritorio(email: str) -> dict:
    return responder(200, {"escritorio": casos.ler_escritorio().executar(email)})
