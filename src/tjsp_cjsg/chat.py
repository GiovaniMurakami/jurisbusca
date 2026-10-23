"""Entrada HTTP da página. Encaminha a pergunta ao harness."""

from __future__ import annotations

import base64
import json
import os
import uuid

_MAX_PERGUNTA = 2000
_MIN_SESSAO = 33


def handler(event, context):
    method = event.get("requestContext", {}).get("http", {}).get("method", "POST")
    if method == "OPTIONS":
        return _http(204, "")
    try:
        pergunta, sessao = parse_body(event)
        resposta = perguntar(pergunta, sessao)
    except ValueError as exc:
        return _http(400, {"erro": str(exc)})
    except Exception as exc:
        return _http(502, {"erro": str(exc)})
    return _http(200, {"resposta": resposta, "sessao": sessao})


def parse_body(event: dict) -> tuple[str, str]:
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
    if not pergunta:
        raise ValueError("Escreva a pergunta.")
    if len(pergunta) > _MAX_PERGUNTA:
        raise ValueError("A pergunta passou de 2000 caracteres.")
    sessao = str(payload.get("sessao") or "").strip() or str(uuid.uuid4())
    if len(sessao) < _MIN_SESSAO:
        raise ValueError("A sessão precisa ter pelo menos 33 caracteres.")
    return pergunta, sessao


def perguntar(pergunta: str, sessao: str, client=None) -> str:
    harness_arn = os.environ["HARNESS_ARN"]
    agent = client or _client()
    response = agent.invoke_harness(
        harnessArn=harness_arn,
        runtimeSessionId=sessao,
        messages=[{"role": "user", "content": [{"text": pergunta}]}],
    )
    parts: list[str] = []
    for event in response["stream"]:
        delta = event.get("contentBlockDelta", {}).get("delta", {})
        if "text" in delta:
            parts.append(delta["text"])
        error = event.get("validationException") or event.get("internalServerException")
        if error:
            raise RuntimeError(str(error))
    return "".join(parts).strip()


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


def _http(status: int, body) -> dict:
    payload = "" if body == "" else json.dumps(body, ensure_ascii=False)
    return {
        "statusCode": status,
        "headers": {
            "content-type": "application/json; charset=utf-8",
            "access-control-allow-origin": "*",
            "access-control-allow-headers": "content-type",
            "access-control-allow-methods": "POST,OPTIONS",
        },
        "body": payload,
    }
