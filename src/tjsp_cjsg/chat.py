"""Entrada HTTP da página. Encaminha a pergunta ao harness."""

from __future__ import annotations

import base64
import json
import os
import uuid

_MAX_PERGUNTA = 2000
_MAX_DOCUMENTO = 12000
_MIN_SESSAO = 33


def handler(event, context):
    method = event.get("requestContext", {}).get("http", {}).get("method", "POST")
    if method == "OPTIONS":
        return _http(204, "")
    try:
        pergunta, documento, sessao = parse_body(event)
        resposta = perguntar(pergunta, sessao, documento)
    except ValueError as exc:
        return _http(400, {"erro": str(exc)})
    except Exception as exc:
        return _http(502, {"erro": erro_publico(exc)})
    return _http(200, {"resposta": resposta, "sessao": sessao})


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
    for event in response["stream"]:
        delta = event.get("contentBlockDelta", {}).get("delta", {})
        if "text" in delta:
            parts.append(delta["text"])
        error = event.get("validationException") or event.get("internalServerException")
        if error:
            raise RuntimeError(str(error))
    return "".join(parts).strip()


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


def _http(status: int, body) -> dict:
    payload = "" if body == "" else json.dumps(body, ensure_ascii=False)
    return {
        "statusCode": status,
        "headers": {"content-type": "application/json; charset=utf-8"},
        "body": payload,
    }
