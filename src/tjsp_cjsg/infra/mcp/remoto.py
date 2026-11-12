"""MCP por HTTP. A outra pessoa cola a URL numa IA, sem processo local."""

from __future__ import annotations

import json
import uuid

from tjsp_cjsg.casos_de_uso.conta.cookie import read_cookie
from tjsp_cjsg.dominio.erros import AuthError
from tjsp_cjsg.infra.mcp.servidor import Session, handle

_SESSAO = "mcp-session-id"


def atender(event: dict, method: str, *, email_de, chamar) -> tuple[int, object, dict[str, str]]:
    if method == "GET":
        return 405, {"erro": "A consulta chega por POST."}, {"allow": "POST, DELETE"}
    if method == "DELETE":
        return 204, "", {}
    if method != "POST":
        return 405, {"erro": "A consulta chega por POST."}, {"allow": "POST, DELETE"}
    try:
        mensagem = json.loads(event.get("body") or "")
    except json.JSONDecodeError:
        return 400, {"erro": "O pedido não é um JSON válido."}, {}
    if not isinstance(mensagem, dict):
        return 400, {"erro": "O pedido precisa ser um objeto."}, {}
    try:
        email = email_de(_token(event))
    except AuthError as exc:
        return 401, _erro(mensagem.get("id"), str(exc)), {"www-authenticate": _autenticacao()}
    if email is None:
        return (
            401,
            _erro(mensagem.get("id"), "Entre para continuar."),
            {"www-authenticate": _autenticacao()},
        )
    sessao = _sessao(event)
    session = Session()
    session.identifier = sessao

    def executor(pergunta: str, documento: str, tribunal: str, atual: Session) -> tuple:
        return chamar(email, pergunta, documento, tribunal, atual.identifier)

    resposta = handle(mensagem, session, executor=executor)
    if resposta is None:
        return 202, "", {}
    return 200, resposta, {_SESSAO: sessao}


def _token(event: dict) -> str:
    cookie = read_cookie(event)
    if cookie:
        return cookie
    header = ""
    for chave, valor in (event.get("headers") or {}).items():
        if str(chave).lower() == "authorization":
            header = str(valor)
            break
    prefixo = "bearer "
    if header.lower().startswith(prefixo):
        return header[len(prefixo) :].strip()
    return ""


def _sessao(event: dict) -> str:
    for chave, valor in (event.get("headers") or {}).items():
        if str(chave).lower() == _SESSAO:
            texto = str(valor).strip()
            if len(texto) >= 33:
                return texto
    return str(uuid.uuid4())


def _autenticacao() -> str:
    from tjsp_cjsg.infra.mcp.oauth import cabecalho_autenticacao

    return cabecalho_autenticacao()


def _erro(request_id, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32001, "message": message}}
