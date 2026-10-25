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
    assert 'action="/oauth/authorize"' not in loopback["body"]
    politica = loopback["headers"]["content-security-policy"]
    assert "form-action https://homologapi.jurisbusca.com.br/ https://homologapi.jurisbusca.com.br/oauth/authorize" in politica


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
