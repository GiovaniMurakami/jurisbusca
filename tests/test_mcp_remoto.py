import json

from tjsp_cjsg.chat import handler
from tjsp_cjsg.store import MemoryStore, set_store

from tests.apoio import acesso_pelo_login, criar_conta, pedir


def setup_function():
    set_store(MemoryStore())


def test_homolog_publishes_its_own_mcp_address(monkeypatch):
    from tjsp_cjsg.casos_de_uso.conta.conexao import _url_publica

    monkeypatch.delenv("MCP_URL", raising=False)
    monkeypatch.setenv("SITE_URL", "https://homolog.jurisbusca.com.br")

    assert _url_publica() == "https://homologapi.jurisbusca.com.br/mcp"

    monkeypatch.setenv("MCP_URL", "https://api.jurisbusca.com.br/mcp")
    monkeypatch.setenv("SITE_URL", "https://homolog.jurisbusca.com.br")

    assert _url_publica() == "https://api.jurisbusca.com.br/mcp"


def test_a_remote_mcp_searches_with_the_login_access(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    monkeypatch.setenv("MCP_URL", "https://api.jurisbusca.com.br/mcp")
    vistas = []

    def responder(pergunta, sessao, documento=""):
        vistas.append((pergunta, sessao, documento))
        return "Consulta no TRT2."

    monkeypatch.setattr("tjsp_cjsg.chat.perguntar", responder)
    from tjsp_cjsg.billing import set_pagamento

    class _Pagamento:
        def encerrar(self, customer_id: str) -> None:
            del customer_id

    set_pagamento(_Pagamento())
    try:
        token = criar_conta("ia@example.com")
        corpo = {"token": acesso_pelo_login("ia@example.com")}
        sessao = "12345678-1234-1234-1234-123456789abc"

        assert pedir("POST", "/conta/conexao", cookie=token)["statusCode"] == 404

        sem_token = handler(
            {
                "requestContext": {"http": {"method": "POST", "path": "/mcp"}},
                "headers": {"origin": "https://claude.ai"},
                "body": json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}),
            },
            None,
        )
        assert sem_token["statusCode"] == 401

        pedido = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": "consultar_jurisprudencia",
                "arguments": {"pergunta": "horas extras em 2024", "tribunal": "TRT2"},
            },
        }
        chamada = handler(
            {
                "requestContext": {"http": {"method": "POST", "path": "/mcp"}},
                "headers": {"authorization": f"Bearer {corpo['token']}", "mcp-session-id": sessao},
                "body": json.dumps(pedido),
            },
            None,
        )
        saida = json.loads(chamada["body"])

        assert chamada["statusCode"] == 200
        assert saida["result"]["isError"] is False
        assert "TRT2" in saida["result"]["content"][0]["text"]
        assert vistas[0][1] == sessao
        assert "buscar_trt2" in vistas[0][0]

        assert pedir("DELETE", "/conta", {"password": "senha-forte"}, cookie=token)["statusCode"] == 204
        revogada = handler(
            {
                "requestContext": {"http": {"method": "POST", "path": "/mcp"}},
                "headers": {"authorization": f"Bearer {corpo['token']}"},
                "body": json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/list"}),
            },
            None,
        )
        assert revogada["statusCode"] == 401
    finally:
        set_pagamento(None)
