import json
import subprocess
import sys

from tjsp_cjsg.mcp_server import Session, handle


class _Response:
    def __init__(self, status: int, payload: dict) -> None:
        self.status = status
        self.headers = {}
        self._body = json.dumps(payload).encode()

    def read(self) -> bytes:
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *_args) -> bool:
        return False


def test_the_tool_names_the_court_and_the_server_explains_it():
    listed = handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, Session())
    ready = handle(
        {"jsonrpc": "2.0", "id": 2, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}},
        Session(),
    )

    ferramenta = listed["result"]["tools"][0]
    assert "tribunal" in ferramenta["inputSchema"]["properties"]
    assert "TRT24" in ferramenta["description"]
    assert "TRT1 a TRT24" in ready["result"]["instructions"]


def test_tool_call_sends_the_court(monkeypatch):
    monkeypatch.setenv("TJSP_SESSAO", "token-da-conta")

    def opener(request, timeout):
        del timeout
        corpo = json.loads(request.data.decode())
        assert corpo["tribunal"] == "TRT2"
        assert corpo["pergunta"] == "horas extras em 2024"
        return _Response(200, {"resposta": "Consulta no TRT2.", "sessao": "x" * 36})

    reply = handle(
        {
            "jsonrpc": "2.0",
            "id": 11,
            "method": "tools/call",
            "params": {
                "name": "consultar_jurisprudencia",
                "arguments": {"pergunta": "horas extras em 2024", "tribunal": "TRT2"},
            },
        },
        Session(),
        opener=opener,
    )

    assert reply["result"]["isError"] is False
    assert "TRT2" in reply["result"]["content"][0]["text"]


def test_tool_call_returns_the_api_answer(monkeypatch):
    monkeypatch.setenv("TJSP_SESSAO", "token-da-conta")

    def opener(request, timeout):
        assert timeout == 150
        assert request.get_header("Cookie") == "tjsp_sessao=token-da-conta"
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


def test_a_long_query_starts_a_new_session(monkeypatch):
    monkeypatch.setenv("TJSP_SESSAO", "token-da-conta")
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


def test_tool_call_without_credentials_does_not_call_the_api(monkeypatch):
    monkeypatch.delenv("TJSP_SESSAO", raising=False)
    monkeypatch.delenv("TJSP_EMAIL", raising=False)
    monkeypatch.delenv("TJSP_PASSWORD", raising=False)
    called = []

    reply = handle(
        {
            "jsonrpc": "2.0",
            "id": 9,
            "method": "tools/call",
            "params": {"name": "consultar_jurisprudencia", "arguments": {"pergunta": "erro médico"}},
        },
        Session(),
        opener=lambda *_args, **_kwargs: called.append(1),
    )

    assert reply["result"]["isError"] is True
    assert "Entre" in reply["result"]["content"][0]["text"]
    assert called == []


def test_tool_call_logs_in_once(monkeypatch):
    monkeypatch.delenv("TJSP_SESSAO", raising=False)
    monkeypatch.setenv("TJSP_EMAIL", "ana@example.com")
    monkeypatch.setenv("TJSP_PASSWORD", "senha-forte")
    monkeypatch.setenv("TJSP_API_URL", "https://api.example/")
    session = Session()
    seen = []

    def opener(request, timeout):
        del timeout
        seen.append(request.full_url)
        if request.full_url.endswith("/login"):
            response = _Response(200, {"email": "ana@example.com"})
            response.headers = {"Set-Cookie": "tjsp_sessao=token-da-conta; HttpOnly"}
            return response
        assert request.get_header("Cookie") == "tjsp_sessao=token-da-conta"
        return _Response(200, {"resposta": "Apelação.", "sessao": "x" * 36})

    first = _call(session, opener)
    second = _call(session, opener)

    assert first["result"]["isError"] is False
    assert second["result"]["isError"] is False
    assert seen == ["https://api.example/login", "https://api.example/", "https://api.example/"]


def test_the_tool_points_to_the_decision_cards():
    ready = handle({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}, Session())
    listed = handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, Session())
    recursos = handle({"jsonrpc": "2.0", "id": 3, "method": "resources/list"}, Session())

    meta = listed["result"]["tools"][0]["_meta"]
    assert "resources" in ready["result"]["capabilities"]
    assert meta["ui"]["resourceUri"] == "ui://jurisbusca/decisoes.html"
    assert meta["openai/outputTemplate"] == "ui://jurisbusca/decisoes.html"
    assert recursos["result"]["resources"][0]["mimeType"] == "text/html;profile=mcp-app"


def test_the_cards_resource_is_self_contained_html():
    lido = handle(
        {"jsonrpc": "2.0", "id": 4, "method": "resources/read", "params": {"uri": "ui://jurisbusca/decisoes.html"}},
        Session(),
    )
    desconhecido = handle(
        {"jsonrpc": "2.0", "id": 5, "method": "resources/read", "params": {"uri": "ui://outro"}},
        Session(),
    )

    conteudo = lido["result"]["contents"][0]
    assert conteudo["mimeType"] == "text/html;profile=mcp-app"
    assert '"ui/initialize"' in conteudo["text"]
    assert "2026-01-26" in conteudo["text"]
    assert "ui/notifications/tool-result" in conteudo["text"]
    assert "innerHTML" not in conteudo["text"]
    assert "<script src" not in conteudo["text"]
    assert desconhecido["error"]["code"] == -32002


def test_the_decisions_go_as_structured_content(monkeypatch):
    monkeypatch.setenv("TJSP_SESSAO", "token-da-conta")
    dados = {"tribunal": "TJSP", "total": 1, "decisoes": [{"processo": "1015366-43.2020.8.26.0008"}]}

    def opener(_request, timeout):
        del timeout
        return _Response(200, {"resposta": "Processo: 1015366-43.2020.8.26.0008", "estruturado": dados})

    reply = _call(Session(), opener)

    assert reply["result"]["structuredContent"] == dados
    assert "1015366-43.2020.8.26.0008" in reply["result"]["content"][0]["text"]


def test_a_failed_call_has_no_structured_content():
    reply = handle(
        {
            "jsonrpc": "2.0",
            "id": 12,
            "method": "tools/call",
            "params": {"name": "consultar_jurisprudencia", "arguments": {"pergunta": "erro médico"}},
        },
        Session(),
        executor=lambda *_args: ("A consulta não foi concluída.", True, {"decisoes": []}),
    )

    assert reply["result"]["isError"] is True
    assert "structuredContent" not in reply["result"]


def _call(session, opener):
    return handle(
        {
            "jsonrpc": "2.0",
            "id": 10,
            "method": "tools/call",
            "params": {"name": "consultar_jurisprudencia", "arguments": {"pergunta": "erro médico"}},
        },
        session,
        opener=opener,
    )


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
