import json

from tjsp_cjsg.chat import handler
from tjsp_cjsg.seguranca import LIMITES, sanitizar
from tjsp_cjsg.store import MemoryStore, set_store


def setup_function():
    set_store(MemoryStore())


def test_a_response_carries_the_helmet_headers():
    response = _request("GET", "/planos")

    headers = response["headers"]
    assert headers["x-content-type-options"] == "nosniff"
    assert headers["x-frame-options"] == "SAMEORIGIN"
    assert headers["referrer-policy"] == "no-referrer"
    assert "frame-ancestors 'self'" in headers["content-security-policy"]
    assert headers["x-request-id"]


def test_an_unknown_origin_is_refused():
    response = _request("GET", "/planos", origin="https://evil.example")

    assert response["statusCode"] == 403
    assert json.loads(response["body"])["erro"] == "Origem não permitida."


def test_a_body_over_100kb_is_refused():
    event = {
        "requestContext": {"http": {"method": "POST", "path": "/login"}},
        "headers": {},
        "body": "x" * 100_001,
    }

    response = handler(event, None)

    assert response["statusCode"] == 413


def test_markup_is_removed_before_the_account_is_created():
    response = _request(
        "POST",
        "/signup",
        {"email": "<b>ana</b>@example.com", "password": "senha-forte", "aceite": True},
    )

    assert response["statusCode"] == 201
    assert json.loads(response["body"])["email"] == "ana@example.com"
    assert "<" not in sanitizar("a<b>c</b>\0d")


def test_login_locks_after_the_auth_window(monkeypatch):
    monkeypatch.setitem(LIMITES, "auth", 2)
    first = _request("POST", "/login", {"email": "ana@example.com", "password": "senha-errada"})
    second = _request("POST", "/login", {"email": "ana@example.com", "password": "senha-errada"})
    third = _request("POST", "/login", {"email": "ana@example.com", "password": "senha-errada"})

    assert first["statusCode"] == 401
    assert second["statusCode"] == 401
    assert third["statusCode"] == 429
    assert json.loads(third["body"])["erro"] == "Muitas tentativas. Tente novamente em 15 minutos."
    assert third["headers"]["ratelimit-remaining"] == "0"


def _request(method: str, path: str, body: dict | None = None, origin: str = "") -> dict:
    headers = {}
    if origin:
        headers["origin"] = origin
    event = {
        "requestContext": {"http": {"method": method, "path": path}, "requestId": "pedido-teste"},
        "headers": headers,
        "body": "" if body is None else json.dumps(body),
    }
    return handler(event, None)
