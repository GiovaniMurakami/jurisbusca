import json
import subprocess
import sys

from tjsp_cjsg.mcp_server import Session, handle


class _Response:
    def __init__(self, status: int, payload: dict) -> None:
        self.status = status
        self._body = json.dumps(payload).encode()

    def read(self) -> bytes:
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *_args) -> bool:
        return False


def test_tool_call_returns_the_api_answer():
    def opener(_request, timeout):
        assert timeout == 150
        return _Response(200, {"resposta": "Apelação. Erro médico.", "sessao": "x" * 36})

    reply = handle(
        {
            "jsonrpc": "2.0",
            "id": 7,
            "method": "tools/call",
            "params": {
                "name": "consultar_jurisprudencia",
                "arguments": {"pergunta": "erro médico oftalmológico"},
            },
        },
        Session(),
        opener=opener,
    )

    content = reply["result"]["content"][0]["text"]
    assert reply["result"]["isError"] is False
    assert "Erro médico" in content


def test_a_long_query_starts_a_new_session():
    session = Session()
    previous = session.identifier

    def opener(_request, timeout):
        del timeout
        return _Response(502, {"erro": "A consulta ficou longa demais para esta página."})

    reply = handle(
        {
            "jsonrpc": "2.0",
            "id": 8,
            "method": "tools/call",
            "params": {"name": "consultar_jurisprudencia", "arguments": {"pergunta": "erro médico"}},
        },
        session,
        opener=opener,
    )

    assert reply["result"]["isError"] is True
    assert session.identifier != previous


def test_server_lists_the_tool():
    proc = subprocess.Popen(
        [sys.executable, "-m", "tjsp_cjsg.mcp_server"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    )
    try:
        _send(proc, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        ready = _recv(proc)
        _send(proc, {"jsonrpc": "2.0", "method": "notifications/initialized"})
        _send(proc, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        listed = _recv(proc)
    finally:
        proc.kill()
        proc.wait(timeout=5)

    assert ready["result"]["serverInfo"]["name"] == "tjsp-jurisprudencia"
    assert listed["result"]["tools"][0]["name"] == "consultar_jurisprudencia"


def _send(proc, message: dict) -> None:
    body = json.dumps(message).encode()
    proc.stdin.write(f"Content-Length: {len(body)}\r\n\r\n".encode() + body)
    proc.stdin.flush()


def _recv(proc) -> dict:
    headers = {}
    while True:
        line = proc.stdout.readline()
        if line in (b"\r\n", b"\n"):
            break
        name, value = line.split(b":", 1)
        headers[name.strip().lower()] = value.strip()
    length = int(headers[b"content-length"])
    return json.loads(proc.stdout.read(length).decode())
