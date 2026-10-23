"""Servidor MCP local. O Claude Code chama a ferramenta; este processo fala com a API."""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
import uuid

DEFAULT_API_URL = "https://djnwfm337syssjcqdmbmylwani0dkrte.lambda-url.us-east-1.on.aws/"
_TIMEOUT_SECONDS = 150

TOOL = {
    "name": "consultar_jurisprudencia",
    "description": (
        "Consulta jurisprudência publicada de segundo grau do TJSP. "
        "Use para tema, número de processo ou texto de petição. "
        "A resposta cita processo, classe, órgão, data, ementa e link do e-SAJ. "
        "Não é parecer jurídico."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "pergunta": {
                "type": "string",
                "description": "Pergunta em português, com o tema ou o número do processo.",
            },
            "documento": {
                "type": "string",
                "description": (
                    "Texto extraído de um PDF ou petição. Opcional. "
                    "No máximo 12000 caracteres. Não envie o arquivo binário."
                ),
            },
        },
        "required": ["pergunta"],
    },
}


class Session:
    def __init__(self) -> None:
        self.identifier = str(uuid.uuid4())

    def reset_if_stuck(self, message: str) -> None:
        if "longa demais" in message.lower():
            self.identifier = str(uuid.uuid4())


def consult(pergunta: str, documento: str, session: Session, opener=None) -> tuple[str, bool]:
    body = json.dumps(
        {
            "pergunta": pergunta.strip(),
            "documento": documento.strip(),
            "sessao": session.identifier,
        },
        ensure_ascii=False,
    ).encode()
    request = urllib.request.Request(
        os.environ.get("TJSP_API_URL", DEFAULT_API_URL),
        data=body,
        headers={"content-type": "application/json"},
        method="POST",
    )
    open_url = opener or urllib.request.urlopen
    try:
        with open_url(request, timeout=_TIMEOUT_SECONDS) as response:
            status = response.status
            payload = json.loads(response.read().decode())
    except urllib.error.HTTPError as exc:
        status = exc.code
        payload = json.loads(exc.read().decode() or "{}")
    text, failed = _outcome(status, payload)
    if failed:
        session.reset_if_stuck(text)
    return text, failed


def _outcome(status: int, payload: dict) -> tuple[str, bool]:
    if status >= 400 or payload.get("erro"):
        return str(payload.get("erro") or "A consulta não foi concluída."), True
    return str(payload.get("resposta") or "A consulta voltou sem texto."), False


def handle(message: dict, session: Session, opener=None) -> dict | None:
    method = message.get("method")
    if method == "notifications/initialized" or method == "notifications/cancelled":
        return None
    request_id = message.get("id")
    if method == "initialize":
        version = (message.get("params") or {}).get("protocolVersion") or "2024-11-05"
        return _result(
            request_id,
            {
                "protocolVersion": version,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "tjsp-jurisprudencia", "version": "0.1.0"},
            },
        )
    if method == "ping":
        return _result(request_id, {})
    if method == "tools/list":
        return _result(request_id, {"tools": [TOOL]})
    if method == "tools/call":
        params = message.get("params") or {}
        if params.get("name") != TOOL["name"]:
            return _error(request_id, f"Ferramenta desconhecida: {params.get('name')}")
        arguments = params.get("arguments") or {}
        pergunta = str(arguments.get("pergunta") or "")
        documento = str(arguments.get("documento") or "")
        if not pergunta.strip() and not documento.strip():
            return _tool_result(request_id, "Escreva a pergunta ou envie o texto do arquivo.", failed=True)
        try:
            text, failed = consult(pergunta, documento, session, opener=opener)
        except Exception as exc:
            return _tool_result(request_id, f"A consulta não foi concluída. {exc}", failed=True)
        return _tool_result(request_id, text, failed=failed)
    if request_id is None:
        return None
    return _error(request_id, f"Método não suportado: {method}")


def serve(stdin, stdout) -> None:
    session = Session()
    while True:
        message = read_message(stdin)
        if message is None:
            return
        response = handle(message, session)
        if response is not None:
            write_message(stdout, response)


def read_message(stream) -> dict | None:
    line = stream.readline()
    if not line:
        return None
    if line.lstrip().startswith(b"{"):
        return json.loads(line.decode())
    headers = _header_line(line)
    while True:
        extra = stream.readline()
        if not extra or extra in (b"\r\n", b"\n"):
            break
        headers.update(_header_line(extra))
    length = int(headers.get("content-length", "0"))
    if length <= 0:
        return None
    return json.loads(stream.read(length).decode())


def write_message(stream, payload: dict) -> None:
    body = json.dumps(payload, ensure_ascii=False).encode()
    stream.write(f"Content-Length: {len(body)}\r\n\r\n".encode() + body)
    stream.flush()


def _header_line(line: bytes) -> dict[str, str]:
    if b":" not in line:
        return {}
    name, value = line.split(b":", 1)
    return {name.decode().strip().lower(): value.decode().strip()}


def _result(request_id, result: dict) -> dict:
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def _error(request_id, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": message}}


def _tool_result(request_id, text: str, *, failed: bool) -> dict:
    return _result(
        request_id,
        {"content": [{"type": "text", "text": text}], "isError": failed},
    )


def main() -> None:
    serve(sys.stdin.buffer, sys.stdout.buffer)


if __name__ == "__main__":
    main()
