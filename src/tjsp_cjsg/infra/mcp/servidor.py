"""Servidor MCP local. O Claude Code chama a ferramenta; este processo fala com a API."""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
import uuid

from tjsp_cjsg.infra.mcp import visao

DEFAULT_API_URL = "https://djnwfm337syssjcqdmbmylwani0dkrte.lambda-url.us-east-1.on.aws/"
_TIMEOUT_SECONDS = 150

_INSTRUCAO = (
    "Consulte jurisprudência publicada de segundo grau com consultar_jurisprudencia. "
    "Sem tribunal, a busca é o TJSP. "
    "A sigla vai no campo tribunal: TJSP, TJAC, TJAL, TJAM, TJMS, TJBA, TJDFT, TJES, TJPA, TJSC "
    "e TRT1 a TRT24. As outras siglas estaduais entram e a resposta explica o limite da página. "
    "Cite processo, classe, órgão, data, ementa e o link inteiro. Não é parecer jurídico."
)

TOOL = {
    "name": "consultar_jurisprudencia",
    "description": (
        "Consulta jurisprudência publicada de segundo grau. "
        "Sem tribunal, a busca é o TJSP. "
        "Tribunais de justiça com leitura: TJSP, TJAC, TJAL, TJAM, TJMS, TJBA, TJDFT, TJES, TJPA e TJSC. "
        "TRT1 a TRT24 leem a jurisprudência nacional da Justiça do Trabalho, filtrada para a região. "
        "As outras siglas estaduais entram e a resposta explica o limite da página. "
        "Use para tema, número de processo ou texto de petição. "
        "A resposta cita processo, classe, órgão, data, ementa e link. "
        "Não é parecer jurídico."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "pergunta": {
                "type": "string",
                "description": "Pergunta em português, com o tema ou o número do processo.",
            },
            "tribunal": {
                "type": "string",
                "description": (
                    "Sigla da corte, como TJSP, TJBA ou TRT2. "
                    "Sem sigla, a busca é o TJSP. TRT1 a TRT24 são as regiões do trabalho."
                ),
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
    "_meta": {
        "ui": {"resourceUri": visao.URI},
        "ui/resourceUri": visao.URI,
        "openai/outputTemplate": visao.URI,
    },
}


class Session:
    def __init__(self) -> None:
        self.identifier = str(uuid.uuid4())
        self.token = ""
        self.estruturado: dict | None = None

    def reset_if_stuck(self, message: str) -> None:
        if "longa demais" in message.lower():
            self.identifier = str(uuid.uuid4())


def consult(
    pergunta: str,
    documento: str,
    session: Session,
    opener=None,
    tribunal: str = "",
) -> tuple[str, bool]:
    open_url = opener or urllib.request.urlopen
    try:
        token = resolve_token(session, open_url)
    except RuntimeError as exc:
        return str(exc), True
    payload = {
        "pergunta": pergunta.strip(),
        "documento": documento.strip(),
        "sessao": session.identifier,
    }
    corte = tribunal.strip()
    if corte:
        payload["tribunal"] = corte
    body = json.dumps(payload, ensure_ascii=False).encode()
    request = urllib.request.Request(
        _endpoint("/"),
        data=body,
        headers={
            "content-type": "application/json",
            "cookie": f"tjsp_sessao={token}",
        },
        method="POST",
    )
    try:
        with open_url(request, timeout=_TIMEOUT_SECONDS) as response:
            status = response.status
            payload = json.loads(response.read().decode())
    except urllib.error.HTTPError as exc:
        status = exc.code
        payload = json.loads(exc.read().decode() or "{}")
    text, failed = _outcome(status, payload)
    estruturado = payload.get("estruturado")
    session.estruturado = estruturado if isinstance(estruturado, dict) and not failed else None
    if failed:
        session.reset_if_stuck(text)
    return text, failed


def resolve_token(session: Session, open_url) -> str:
    if session.token:
        return session.token
    configured = os.environ.get("TJSP_SESSAO", "").strip()
    if configured:
        session.token = configured
        return configured
    email = os.environ.get("TJSP_EMAIL", "").strip()
    password = os.environ.get("TJSP_PASSWORD", "").strip()
    if not email or not password:
        raise RuntimeError("Entre para continuar.")
    session.token = _login(email, password, open_url)
    return session.token


def _login(email: str, password: str, open_url) -> str:
    body = json.dumps({"email": email, "password": password}, ensure_ascii=False).encode()
    request = urllib.request.Request(
        _endpoint("/login"),
        data=body,
        headers={"content-type": "application/json"},
        method="POST",
    )
    try:
        with open_url(request, timeout=_TIMEOUT_SECONDS) as response:
            status = response.status
            payload = json.loads(response.read().decode() or "{}")
            token = _cookie_token(response)
    except urllib.error.HTTPError as exc:
        payload = json.loads(exc.read().decode() or "{}")
        raise RuntimeError(str(payload.get("erro") or "Entre para continuar.")) from exc
    if status >= 400 or not token:
        raise RuntimeError(str(payload.get("erro") or "A entrada não devolveu a sessão."))
    return token


def _cookie_token(response) -> str:
    headers = getattr(response, "headers", None)
    header = ""
    if headers is not None:
        header = headers.get("Set-Cookie") or headers.get("set-cookie") or ""
    prefix = "tjsp_sessao="
    for piece in str(header).split(";"):
        item = piece.strip()
        if item.startswith(prefix):
            return item[len(prefix) :]
    return ""


def _endpoint(suffix: str) -> str:
    base = os.environ.get("TJSP_API_URL", DEFAULT_API_URL).rstrip("/")
    return f"{base}{suffix}"


def _outcome(status: int, payload: dict) -> tuple[str, bool]:
    if status >= 400 or payload.get("erro"):
        return str(payload.get("erro") or "A consulta não foi concluída."), True
    return str(payload.get("resposta") or "A consulta voltou sem texto."), False


def handle(message: dict, session: Session, opener=None, executor=None) -> dict | None:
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
                "capabilities": {"tools": {}, "resources": {}},
                "serverInfo": {"name": "tjsp-jurisprudencia", "version": "0.1.0"},
                "instructions": _INSTRUCAO,
            },
        )
    if method == "ping":
        return _result(request_id, {})
    if method == "tools/list":
        return _result(request_id, {"tools": [TOOL]})
    if method == "resources/list":
        return _result(request_id, {"resources": [visao.RECURSO]})
    if method == "resources/templates/list":
        return _result(request_id, {"resourceTemplates": []})
    if method == "resources/read":
        uri = str((message.get("params") or {}).get("uri") or "")
        if uri != visao.URI:
            return _error(request_id, f"Recurso desconhecido: {uri}", code=-32002)
        conteudo = {
            "uri": visao.URI,
            "mimeType": visao.MIME,
            "text": visao.HTML,
            "_meta": {"ui": {"prefersBorder": False}},
        }
        return _result(request_id, {"contents": [conteudo]})
    if method == "tools/call":
        params = message.get("params") or {}
        if params.get("name") != TOOL["name"]:
            return _error(request_id, f"Ferramenta desconhecida: {params.get('name')}")
        arguments = params.get("arguments") or {}
        pergunta = str(arguments.get("pergunta") or "")
        documento = str(arguments.get("documento") or "")
        tribunal = str(arguments.get("tribunal") or "")
        if not pergunta.strip() and not documento.strip():
            return _tool_result(request_id, "Escreva a pergunta ou envie o texto do arquivo.", failed=True)
        session.estruturado = None
        try:
            if executor is not None:
                saida = executor(pergunta, documento, tribunal, session)
            else:
                saida = consult(pergunta, documento, session, opener=opener, tribunal=tribunal)
        except Exception as exc:
            return _tool_result(request_id, f"A consulta não foi concluída. {exc}", failed=True)
        text, failed = saida[0], saida[1]
        estruturado = saida[2] if len(saida) > 2 else session.estruturado
        return _tool_result(request_id, text, failed=failed, estruturado=estruturado)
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


def _error(request_id, message: str, *, code: int = -32601) -> dict:
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def _tool_result(request_id, text: str, *, failed: bool, estruturado: dict | None = None) -> dict:
    resultado: dict = {"content": [{"type": "text", "text": text}], "isError": failed}
    if estruturado and not failed:
        resultado["structuredContent"] = estruturado
    return _result(request_id, resultado)


def main() -> None:
    serve(sys.stdin.buffer, sys.stdout.buffer)


if __name__ == "__main__":
    main()
