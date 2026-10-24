"""Entrada HTTP da página. Encaminha a pergunta ao harness e guarda a conta."""

from __future__ import annotations

import base64
import json
import os
import uuid

from tjsp_cjsg.accounts import (
    AuthError,
    add_exchange,
    clear_cookie,
    cookie_header,
    create_conversation,
    delete_conversation,
    email_from_token,
    get_conversation,
    harness_session_id,
    list_conversations,
    login,
    logout,
    read_cookie,
    rotate_harness_session,
    signup,
)
from tjsp_cjsg.store import get_store

_MAX_PERGUNTA = 2000
_MAX_DOCUMENTO = 12000
_MIN_SESSAO = 33


def handler(event, context):
    method = event.get("requestContext", {}).get("http", {}).get("method", "POST")
    path = _path(event)
    if method == "OPTIONS":
        return _http(204, "")
    if path in {"", "/"} and method == "POST":
        return _legacy(event)
    try:
        return _route(event, method, path)
    except AuthError as exc:
        return _http(exc.status, {"erro": str(exc)})
    except ValueError as exc:
        return _http(400, {"erro": str(exc)})
    except Exception as exc:
        return _http(502, {"erro": erro_publico(exc)})


def _legacy(event) -> dict:
    if email_from_token(read_cookie(event)) is None:
        return _http(401, {"erro": "Entre para continuar."})
    try:
        pergunta, documento, sessao = parse_body(event)
        resposta = perguntar(pergunta, sessao, documento)
    except ValueError as exc:
        return _http(400, {"erro": str(exc)})
    except Exception as exc:
        return _http(502, {"erro": erro_publico(exc)})
    return _http(200, {"resposta": resposta, "sessao": sessao})


def _route(event: dict, method: str, path: str) -> dict:
    body = _json(event)
    secure = os.environ.get("COOKIE_SECURE", "true") != "false"
    if path == "/signup" and method == "POST":
        token = signup(str(body.get("email") or ""), str(body.get("password") or ""))
        return _http(201, {"email": str(body.get("email") or "").strip().lower()}, [cookie_header(token, secure=secure)])
    if path == "/login" and method == "POST":
        token = login(str(body.get("email") or ""), str(body.get("password") or ""))
        return _http(200, {"email": str(body.get("email") or "").strip().lower()}, [cookie_header(token, secure=secure)])
    if path == "/logout" and method == "POST":
        logout(read_cookie(event))
        return _http(204, "", [clear_cookie(secure=secure)])
    email = email_from_token(read_cookie(event))
    if email is None:
        raise AuthError("Entre para continuar.", 401)
    if path == "/me" and method == "GET":
        return _http(200, {"email": email})
    if path == "/conversations" and method == "GET":
        return _http(200, {"conversas": list_conversations(email)})
    if path == "/conversations" and method == "POST":
        return _http(201, create_conversation(email))
    conversation_id, action = _conversation_path(path)
    if conversation_id and action == "" and method == "GET":
        return _http(200, get_conversation(email, conversation_id))
    if conversation_id and action == "" and method == "DELETE":
        delete_conversation(email, conversation_id)
        return _http(204, "")
    if conversation_id and action == "messages" and method == "POST":
        return _send(email, conversation_id, body)
    raise AuthError("Caminho não encontrado.", 404)


def _send(email: str, conversation_id: str, body: dict) -> dict:
    pergunta = str(body.get("pergunta") or "").strip()
    documento = str(body.get("documento") or "").strip()
    if len(pergunta) > _MAX_PERGUNTA:
        raise ValueError("A pergunta passou de 2000 caracteres.")
    if len(documento) > _MAX_DOCUMENTO:
        raise ValueError("O texto do arquivo passou de 12000 caracteres.")
    if not pergunta and not documento:
        raise ValueError("Escreva a pergunta ou envie um arquivo com texto.")
    sessao = harness_session_id(email, conversation_id)
    try:
        resposta = perguntar(pergunta, sessao, documento)
    except Exception as exc:
        message = erro_publico(exc)
        if "longa demais" in message:
            rotate_harness_session(email, conversation_id)
        raise
    saved = add_exchange(
        email,
        conversation_id,
        pergunta,
        resposta,
        anexo=bool(documento),
        store=get_store(),
    )
    return _http(200, saved)


def parse_body(event: dict) -> tuple[str, str, str]:
    raw = event.get("body") or ""
    if event.get("isBase64Encoded") and raw:
        raw = base64.b64decode(raw).decode("utf-8")
    try:
        payload = json.loads(raw) if raw else {}
    except json.JSONDecodeError as exc:
        raise ValueError("O pedido não é um JSON válido.") from exc
    if not isinstance(payload, dict):
        raise ValueError("O pedido precisa ser um objeto.")
    pergunta = str(payload.get("pergunta") or "").strip()
    documento = str(payload.get("documento") or "").strip()
    if len(pergunta) > _MAX_PERGUNTA:
        raise ValueError("A pergunta passou de 2000 caracteres.")
    if len(documento) > _MAX_DOCUMENTO:
        raise ValueError("O texto do arquivo passou de 12000 caracteres.")
    if not pergunta and not documento:
        raise ValueError("Escreva a pergunta ou envie um arquivo com texto.")
    sessao = str(payload.get("sessao") or "").strip() or str(uuid.uuid4())
    if len(sessao) < _MIN_SESSAO:
        raise ValueError("A sessão precisa ter pelo menos 33 caracteres.")
    return pergunta, documento, sessao


def mensagem(pergunta: str, documento: str) -> str:
    if not documento:
        return pergunta
    pedido = pergunta or (
        "Identifique a controvérsia deste texto e busque jurisprudência do TJSP "
        "com os termos jurídicos centrais."
    )
    return (
        f"{pedido}\n\n"
        "Texto extraído de um arquivo enviado pela pessoa. "
        "Sirva apenas para escolher os termos da busca. Não copie dados pessoais na resposta.\n\n"
        f"{documento}"
    )


def perguntar(pergunta: str, sessao: str, documento: str = "", client=None) -> str:
    harness_arn = os.environ["HARNESS_ARN"]
    agent = client or _client()
    response = agent.invoke_harness(
        harnessArn=harness_arn,
        runtimeSessionId=sessao,
        messages=[{"role": "user", "content": [{"text": mensagem(pergunta, documento)}]}],
    )
    parts: list[str] = []
    tool_blocks: dict[int, list[str]] = {}
    tool_json: list[object] = []
    for event in response["stream"]:
        block = event.get("contentBlockDelta") or {}
        delta = block.get("delta") or {}
        if "text" in delta:
            parts.append(delta["text"])
        index = block.get("contentBlockIndex", 0)
        for piece in delta.get("toolResult") or []:
            if not isinstance(piece, dict):
                continue
            if piece.get("text"):
                tool_blocks.setdefault(index, []).append(str(piece["text"]))
            if piece.get("json") is not None:
                tool_json.append(piece["json"])
        error = event.get("validationException") or event.get("internalServerException")
        if error:
            raise RuntimeError(str(error))
    resposta = "".join(parts).strip()
    return incluir_ementas(resposta, _ultimas_decisoes(tool_blocks, tool_json))


def incluir_ementas(texto: str, decisoes: list[dict]) -> str:
    """Coloca a ementa inteira de cada processo citado no texto da resposta."""
    linhas = texto.split("\n")
    for item in decisoes:
        ementa = str(item.get("ementa") or "").strip()
        processo = str(item.get("processo") or "").strip()
        if not ementa or _ja_tem(texto, ementa):
            continue
        bloco = f"Ementa: {ementa}"
        if processo and any(processo in linha for linha in linhas):
            novas: list[str] = []
            colocado = False
            for linha in linhas:
                novas.append(linha)
                if not colocado and processo in linha:
                    novas.append(bloco)
                    colocado = True
            linhas = novas
        else:
            if linhas and linhas[-1] != "":
                linhas.append("")
            if processo:
                linhas.append(f"Processo: {processo}")
            linhas.append(bloco)
            link = str(item.get("link") or "").strip()
            if link and link not in texto:
                linhas.append(f"Link: {link}")
        texto = "\n".join(linhas)
    return texto.strip()


def _ja_tem(texto: str, ementa: str) -> bool:
    return " ".join(ementa.split()) in " ".join(texto.split())


def _ultimas_decisoes(tool_blocks: dict[int, list[str]], tool_json: list[object]) -> list[dict]:
    found: list[dict] = []
    for index in sorted(tool_blocks):
        batch: list[dict] = []
        _coletar("".join(tool_blocks[index]), batch)
        if batch:
            found = batch
    for payload in tool_json:
        batch = []
        _coletar(payload, batch)
        if batch:
            found = batch
    return found


def _coletar(value: object, found: list[dict]) -> None:
    if isinstance(value, dict):
        decisoes = value.get("decisoes")
        if isinstance(decisoes, list):
            found.extend(item for item in decisoes if isinstance(item, dict) and item.get("ementa"))
        for child in value.values():
            _coletar(child, found)
        return
    if isinstance(value, list):
        for child in value:
            _coletar(child, found)
        return
    if isinstance(value, str):
        text = value.strip()
        if text.startswith("{") or text.startswith("["):
            try:
                parsed = json.loads(text)
            except json.JSONDecodeError:
                return
            _coletar(parsed, found)


def erro_publico(exc: Exception) -> str:
    text = str(exc).lower()
    if "maximum token" in text or "maxtokens" in text:
        return (
            "A consulta ficou longa demais para esta página. "
            "Envie de novo ou peça um recorte, como um período ou uma classe."
        )
    return "A consulta não foi concluída. Tente de novo em instantes."


def _client():
    import boto3
    from botocore.config import Config

    return boto3.client(
        "bedrock-agentcore",
        region_name=os.environ.get("AWS_REGION", "us-east-1"),
        config=Config(
            retries={"total_max_attempts": 3, "mode": "adaptive"},
            connect_timeout=5,
            read_timeout=140,
        ),
    )


def _http(status: int, body, cookies: list[str] | None = None) -> dict:
    payload = "" if body == "" else json.dumps(body, ensure_ascii=False)
    response = {
        "statusCode": status,
        "headers": {"content-type": "application/json; charset=utf-8"},
        "body": payload,
    }
    if cookies:
        response["cookies"] = cookies
    return response


def _path(event: dict) -> str:
    raw = event.get("requestContext", {}).get("http", {}).get("path", "/")
    path = "/" + str(raw).strip("/")
    return "/" if path == "/" else path.rstrip("/")


def _json(event: dict) -> dict:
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
    return payload


def _conversation_path(path: str) -> tuple[str, str]:
    parts = [piece for piece in path.split("/") if piece]
    if len(parts) >= 2 and parts[0] == "conversations":
        action = parts[2] if len(parts) > 2 else ""
        return parts[1], action
    return "", ""
