"""Leitura do evento da Function URL e montagem da resposta HTTP."""

from __future__ import annotations

import base64
import json
import uuid
from contextvars import ContextVar

from tjsp_cjsg.dominio.entidade.corte import codigo_tribunal, tribunais_aceitos
from tjsp_cjsg.helpers.seguranca import cabecalhos, sanitizar


MAX_PERGUNTA = 2000


MAX_DOCUMENTO = 12000


MIN_SESSAO = 33


anotacoes: ContextVar[dict[str, str]] = ContextVar("anotacoes", default={})


def parse_body(event: dict) -> tuple[str, str, str, str]:
    raw = event.get("body") or ""
    if event.get("isBase64Encoded") and raw:
        raw = base64.b64decode(raw).decode("utf-8")
    try:
        payload = json.loads(raw) if raw else {}
    except json.JSONDecodeError as exc:
        raise ValueError("O pedido não é um JSON válido.") from exc
    if not isinstance(payload, dict):
        raise ValueError("O pedido precisa ser um objeto.")
    payload = sanitizar(payload)
    pergunta = str(payload.get("pergunta") or "").strip()
    documento = str(payload.get("documento") or "").strip()
    if len(pergunta) > MAX_PERGUNTA:
        raise ValueError("A pergunta passou de 2000 caracteres.")
    if len(documento) > MAX_DOCUMENTO:
        raise ValueError("O texto do arquivo passou de 12000 caracteres.")
    if not pergunta and not documento:
        raise ValueError("Escreva a pergunta ou envie um arquivo com texto.")
    sessao = str(payload.get("sessao") or "").strip() or str(uuid.uuid4())
    if len(sessao) < MIN_SESSAO:
        raise ValueError("A sessão precisa ter pelo menos 33 caracteres.")
    return pergunta, documento, sessao, tribunal_informado(payload.get("tribunal"))


def tribunal_informado(value: object) -> str:
    text = str(value or "").strip()
    if not text:
        return ""
    try:
        return codigo_tribunal(text)
    except KeyError as exc:
        raise ValueError(f"tribunal aceita {tribunais_aceitos()}.") from exc


def responder(status: int, body, cookies: list[str] | None = None) -> dict:
    payload = "" if body == "" else json.dumps(body, ensure_ascii=False)
    headers = cabecalhos()
    headers.update(anotacoes.get())
    headers["content-type"] = "application/json; charset=utf-8"
    response = {
        "statusCode": status,
        "headers": headers,
        "body": payload,
    }
    if cookies:
        response["cookies"] = cookies
    return response


def corpo_bruto(event: dict) -> bytes:
    raw = event.get("body") or ""
    if event.get("isBase64Encoded") and raw:
        return base64.b64decode(raw)
    if isinstance(raw, bytes):
        return raw
    return str(raw).encode("utf-8")


def cabecalho(event: dict, name: str) -> str:
    headers = event.get("headers") or {}
    for key, value in headers.items():
        if str(key).lower() == name:
            return str(value)
    return ""


def caminho_do_evento(event: dict) -> str:
    raw = event.get("requestContext", {}).get("http", {}).get("path", "/")
    path = "/" + str(raw).strip("/")
    return "/" if path == "/" else path.rstrip("/")


def json_do_pedido(event: dict) -> dict:
    raw = event.get("body") or ""
    if event.get("isBase64Encoded") and raw:
        raw = base64.b64decode(raw).decode("utf-8")
    if not raw:
        return {}
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError("O pedido não é um JSON válido.") from exc
    if not isinstance(payload, dict):
        raise ValueError("O pedido precisa ser um objeto.")
    limpo = sanitizar(payload)
    if not isinstance(limpo, dict):
        raise ValueError("O pedido precisa ser um objeto.")
    return limpo


def token_compartilhado(path: str) -> str:
    parts = [piece for piece in path.split("/") if piece]
    if len(parts) == 2 and parts[0] == "compartilhamentos":
        return parts[1]
    return ""


def conversa_e_acao(path: str) -> tuple[str, str]:
    parts = [piece for piece in path.split("/") if piece]
    if len(parts) >= 2 and parts[0] == "conversations":
        action = parts[2] if len(parts) > 2 else ""
        return parts[1], action
    return "", ""
