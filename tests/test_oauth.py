import base64
import hashlib
import json
from urllib.parse import parse_qs, urlparse

from tjsp_cjsg.billing import conceder_plano, set_pagamento
from tjsp_cjsg.chat import handler
from tjsp_cjsg.infra.ses.correio import memoria
from tjsp_cjsg.store import MemoryStore, set_store

_REDIRECT = "https://claude.ai/api/mcp/auth_callback"


def setup_function():
    set_store(MemoryStore())


def teardown_function():
    set_pagamento(None)


def test_claude_signs_in_with_the_account_and_receives_a_bearer(monkeypatch):
    monkeypatch.setenv("MCP_URL", "https://homologapi.jurisbusca.com.br/mcp")
    monkeypatch.setenv("COOKIE_SECURE", "false")
    _conta("ia@example.com")
    verifier = "a" * 48
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()

    recurso = json.loads(_chamar("GET", "/.well-known/oauth-protected-resource/mcp")["body"])
    servidor = json.loads(_chamar("GET", "/.well-known/oauth-authorization-server")["body"])
    assert recurso["resource"] == "https://homologapi.jurisbusca.com.br/mcp"
    assert servidor["code_challenge_methods_supported"] == ["S256"]
    assert servidor["client_id_metadata_document_supported"] is True

    registro = json.loads(
        _chamar(
            "POST",
            "/oauth/register",
            json.dumps({"client_name": "Claude", "redirect_uris": [_REDIRECT, "http://localhost/callback"]}),
        )["body"]
    )
    pedido = {
        "response_type": "code",
        "client_id": registro["client_id"],
        "redirect_uri": _REDIRECT,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "state": "abc",
        "email": "ia@example.com",
        "password": "senha-forte",
    }
    autorizacao = _chamar("POST", "/oauth/authorize", _form(pedido), tipo="application/x-www-form-urlencoded")
    consulta = parse_qs(urlparse(autorizacao["headers"]["location"]).query)

    assert autorizacao["statusCode"] == 302
    assert consulta["state"] == ["abc"]

    troca = json.loads(
        _chamar(
            "POST",
            "/oauth/token",
            _form(
                {
                    "grant_type": "authorization_code",
                    "code": consulta["code"][0],
                    "redirect_uri": _REDIRECT,
                    "client_id": registro["client_id"],
                    "code_verifier": verifier,
                }
            ),
            tipo="application/x-www-form-urlencoded",
        )["body"]
    )
    chamada = _chamar(
        "POST",
        "/mcp",
        json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}),
        headers={"authorization": f"Bearer {troca['access_token']}"},
    )
    saida = json.loads(chamada["body"])

    assert chamada["statusCode"] == 200
    assert saida["result"]["tools"][0]["name"] == "consultar_jurisprudencia"

    renovado = json.loads(
        _chamar(
            "POST",
            "/oauth/token",
            _form(
                {
                    "grant_type": "refresh_token",
                    "refresh_token": troca["refresh_token"],
                    "client_id": registro["client_id"],
                }
            ),
            tipo="application/x-www-form-urlencoded",
        )["body"]
    )
    repetido = _chamar(
        "POST",
        "/oauth/token",
        _form(
            {
                "grant_type": "refresh_token",
                "refresh_token": troca["refresh_token"],
                "client_id": registro["client_id"],
            }
        ),
        tipo="application/x-www-form-urlencoded",
    )

    assert renovado["access_token"] != troca["access_token"]
    assert json.loads(repetido["body"])["error"] == "invalid_grant"

    loopback = _chamar(
        "GET",
        "/oauth/authorize",
        consulta={
            "response_type": "code",
            "client_id": registro["client_id"],
            "redirect_uri": "http://localhost:3118/callback",
            "code_challenge": challenge,
            "code_challenge_method": "S256",
        },
    )
    assert loopback["statusCode"] == 200
    assert "localhost" in loopback["body"]
    assert 'action="https://homologapi.jurisbusca.com.br/oauth/authorize"' in loopback["body"]
    assert "form-action *" in loopback["headers"]["content-security-policy"]


def test_authorize_offers_the_terms_before_returning_the_code(monkeypatch):
    monkeypatch.setenv("MCP_URL", "https://homologapi.jurisbusca.com.br/mcp")
    monkeypatch.setenv("SITE_URL", "https://homolog.jurisbusca.com.br")
    monkeypatch.setenv("COOKIE_SECURE", "false")
    _conta("sem-termos@example.com")
    from tjsp_cjsg.store import get_store

    perfil = get_store().get("USER#sem-termos@example.com", "PROFILE")
    perfil.pop("termosAceitosEm", None)
    perfil.pop("termosVersao", None)
    get_store().put(perfil)
    registro = json.loads(
        _chamar(
            "POST",
            "/oauth/register",
            json.dumps({"client_name": "Claude", "redirect_uris": [_REDIRECT]}),
        )["body"]
    )
    pedido = {
        "response_type": "code",
        "client_id": registro["client_id"],
        "redirect_uri": _REDIRECT,
        "code_challenge": "a" * 43,
        "code_challenge_method": "S256",
        "email": "sem-termos@example.com",
        "password": "senha-forte",
    }
    pagina = _chamar("POST", "/oauth/authorize", _form(pedido), tipo="application/x-www-form-urlencoded")

    assert pagina["statusCode"] == 200
    assert 'name="aceite"' in pagina["body"]
    assert "https://homolog.jurisbusca.com.br/termos" in pagina["body"]
    assert "https://homolog.jurisbusca.com.br/privacidade" in pagina["body"]
    assert pagina["cookies"][0].startswith("tjsp_sessao=")

    autorizado = _chamar(
        "POST",
        "/oauth/authorize",
        _form({**pedido, "aceite": "true"}),
        tipo="application/x-www-form-urlencoded",
        headers={"cookie": pagina["cookies"][0]},
    )

    assert autorizado["statusCode"] == 302
    assert "code=" in autorizado["headers"]["location"]
    assert get_store().get("USER#sem-termos@example.com", "PROFILE")["termosVersao"]


def test_a_connection_from_before_new_terms_reopens_the_authorization(monkeypatch):
    monkeypatch.setenv("MCP_URL", "https://homologapi.jurisbusca.com.br/mcp")
    monkeypatch.setenv("COOKIE_SECURE", "false")
    _conta("antiga@example.com")
    from tjsp_cjsg.store import get_store

    registro = json.loads(_chamar("POST", "/oauth/register", json.dumps({"client_name": "Claude Code", "redirect_uris": [_REDIRECT]}))["body"])
    verifier = "b" * 48
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    pedido = {
        "response_type": "code",
        "client_id": registro["client_id"],
        "redirect_uri": _REDIRECT,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "email": "antiga@example.com",
        "password": "senha-forte",
    }
    autorizacao = _chamar("POST", "/oauth/authorize", _form(pedido), tipo="application/x-www-form-urlencoded")
    codigo = parse_qs(urlparse(autorizacao["headers"]["location"]).query)["code"][0]
    troca = json.loads(
        _chamar(
            "POST",
            "/oauth/token",
            _form({"grant_type": "authorization_code", "code": codigo, "redirect_uri": _REDIRECT, "client_id": registro["client_id"], "code_verifier": verifier}),
            tipo="application/x-www-form-urlencoded",
        )["body"]
    )
    perfil = get_store().get("USER#antiga@example.com", "PROFILE")
    perfil["termosVersao"] = "2026-10-25"
    get_store().put(perfil)

    chamada = _chamar(
        "POST",
        "/mcp",
        json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}),
        headers={"authorization": f"Bearer {troca['access_token']}"},
    )
    renovado = json.loads(
        _chamar(
            "POST",
            "/oauth/token",
            _form({"grant_type": "refresh_token", "refresh_token": troca["refresh_token"], "client_id": registro["client_id"]}),
            tipo="application/x-www-form-urlencoded",
        )["body"]
    )
    pagina = _chamar("POST", "/oauth/authorize", _form(pedido), tipo="application/x-www-form-urlencoded")

    assert chamada["statusCode"] == 401
    assert "termos" in json.loads(chamada["body"])["error"]["message"]
    assert "resource_metadata=" in chamada["headers"]["www-authenticate"]
    assert renovado["error"] == "invalid_grant"
    assert 'name="aceite"' in pagina["body"]


def test_cursor_registers_with_its_custom_scheme_left_out(monkeypatch):
    monkeypatch.setenv("MCP_URL", "https://api.jurisbusca.com.br/mcp")
    pedidas = [
        "cursor://anysphere.cursor-mcp/oauth/callback",
        "https://www.cursor.com/agents/mcp/oauth/callback",
        "http://localhost:8787/callback",
    ]
    resposta = _chamar("POST", "/oauth/register", json.dumps({"client_name": "Cursor", "redirect_uris": pedidas}))
    registro = json.loads(resposta["body"])

    assert resposta["statusCode"] == 201
    assert registro["redirect_uris"] == pedidas[1:]
    for volta in pedidas[1:]:
        pagina = _chamar(
            "GET",
            "/oauth/authorize",
            consulta={
                "response_type": "code",
                "client_id": registro["client_id"],
                "redirect_uri": volta,
                "code_challenge": "a" * 43,
                "code_challenge_method": "S256",
            },
        )
        assert pagina["statusCode"] == 200, volta
    recusada = _chamar(
        "GET",
        "/oauth/authorize",
        consulta={
            "response_type": "code",
            "client_id": registro["client_id"],
            "redirect_uri": pedidas[0],
            "code_challenge": "a" * 43,
            "code_challenge_method": "S256",
        },
    )
    assert recusada["statusCode"] == 400


def test_vscode_authorizes_on_any_loopback_port(monkeypatch):
    monkeypatch.setenv("MCP_URL", "https://api.jurisbusca.com.br/mcp")
    registro = json.loads(
        _chamar(
            "POST",
            "/oauth/register",
            json.dumps(
                {
                    "client_name": "Visual Studio Code",
                    "application_type": "native",
                    "token_endpoint_auth_method": "none",
                    "redirect_uris": [
                        "https://insiders.vscode.dev/redirect",
                        "https://vscode.dev/redirect",
                        "http://127.0.0.1/",
                        "http://127.0.0.1:33418/",
                    ],
                }
            ),
        )["body"]
    )
    pagina = _chamar(
        "GET",
        "/oauth/authorize",
        consulta={
            "response_type": "code",
            "client_id": registro["client_id"],
            "redirect_uri": "http://127.0.0.1:59656/",
            "code_challenge": "a" * 43,
            "code_challenge_method": "S256",
        },
    )

    assert len(registro["redirect_uris"]) == 4
    assert pagina["statusCode"] == 200


def test_a_registration_without_a_usable_redirect_is_refused(monkeypatch):
    monkeypatch.setenv("MCP_URL", "https://api.jurisbusca.com.br/mcp")
    resposta = _chamar(
        "POST",
        "/oauth/register",
        json.dumps({"client_name": "App", "redirect_uris": ["cursor://anysphere.cursor-mcp/oauth/callback", "http://exemplo.com/volta"]}),
    )

    assert resposta["statusCode"] == 400
    assert json.loads(resposta["body"])["error"] == "invalid_redirect_uri"


def test_mcp_points_claude_at_the_metadata(monkeypatch):
    monkeypatch.setenv("MCP_URL", "https://api.jurisbusca.com.br/mcp")
    resposta = _chamar("POST", "/mcp", json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}))
    assert "resource_metadata=" in resposta["headers"]["www-authenticate"]
    assert resposta["headers"]["www-authenticate"].endswith("/.well-known/oauth-protected-resource/mcp\"")


def _conta(email: str) -> None:
    assert _chamar("POST", "/signup", json.dumps({"email": email, "password": "senha-forte", "aceite": True}))["statusCode"] == 201
    assert _chamar("POST", "/confirmar", json.dumps({"token": memoria().ultimo_token()}))["statusCode"] == 200
    conceder_plano(email, "teste", customer_id="cus", subscription_id="sub", periodo_fim="2099-01-01T00:00:00+00:00")


def _chamar(method: str, path: str, body: str = "", *, tipo: str = "application/json", headers: dict | None = None, consulta: dict | None = None) -> dict:
    event = {
        "requestContext": {"http": {"method": method, "path": path}},
        "headers": {"content-type": tipo, **(headers or {})},
        "body": body,
        "queryStringParameters": consulta,
    }
    return handler(event, None)


def _form(campos: dict) -> str:
    from urllib.parse import urlencode

    return urlencode(campos)
