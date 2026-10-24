import json

from tjsp_cjsg.accounts import cookie_header
from tjsp_cjsg.billing import conceder_plano
from tjsp_cjsg.chat import handler
from tjsp_cjsg.store import MemoryStore, set_store


def setup_function():
    set_store(MemoryStore())


def test_login_sets_an_httponly_cookie(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "true")
    created = _request("POST", "/signup", {"email": "ana@example.com", "password": "senha-forte"})

    assert created["statusCode"] == 201
    cookie = created["cookies"][0]
    assert cookie.startswith("tjsp_sessao=")
    assert "HttpOnly" in cookie
    assert "Secure" in cookie
    assert "SameSite=Lax" in cookie
    assert "tjsp_sessao=" + _token(cookie) not in created["body"]

    me = _request("GET", "/me", cookie=_token(cookie))
    assert me["statusCode"] == 200
    assert json.loads(me["body"])["email"] == "ana@example.com"


def test_a_conversation_keeps_the_same_harness_session(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    sessions = []
    monkeypatch.setattr(
        "tjsp_cjsg.chat.perguntar",
        lambda pergunta, sessao, documento="": sessions.append(sessao) or f"achei {pergunta}",
    )
    token = _token(_request("POST", "/signup", {"email": "bia@example.com", "password": "senha-forte"})["cookies"][0])
    conceder_plano(
        "bia@example.com",
        "teste",
        customer_id="cus_teste",
        subscription_id="sub_teste",
        periodo_fim="2099-01-01T00:00:00+00:00",
    )
    created = _request("POST", "/conversations", cookie=token)
    conversation_id = json.loads(created["body"])["id"]

    first = _request(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "erro médico oftalmológico"},
        cookie=token,
    )
    second = _request(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "e o que diz sobre dano moral?"},
        cookie=token,
    )

    assert first["statusCode"] == 200
    assert sessions[0] == sessions[1]
    body = json.loads(second["body"])
    assert [item["papel"] for item in body["mensagens"]] == ["user", "assistant", "user", "assistant"]
    assert body["titulo"] == "erro médico oftalmológico"


def test_the_selected_court_reaches_the_agent_and_stays_on_the_message(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    recebidas = []
    monkeypatch.setattr(
        "tjsp_cjsg.chat.perguntar",
        lambda pergunta, sessao, documento="": recebidas.append(pergunta) or "achei",
    )
    token = _token(_request("POST", "/signup", {"email": "cia@example.com", "password": "senha-forte"})["cookies"][0])
    conceder_plano(
        "cia@example.com",
        "teste",
        customer_id="cus",
        subscription_id="sub",
        periodo_fim="2099-01-01T00:00:00+00:00",
    )
    created = _request("POST", "/conversations", cookie=token)
    conversation_id = json.loads(created["body"])["id"]

    response = _request(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "horas extras", "tribunal": "TRT-15"},
        cookie=token,
    )

    assert response["statusCode"] == 200
    assert "TRT15" in recebidas[0]
    assert "horas extras" in recebidas[0]
    mensagem = json.loads(response["body"])["mensagens"][0]
    assert mensagem["texto"] == "horas extras"
    assert mensagem["tribunal"] == "TRT15"


def test_an_unknown_court_is_refused(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    token = _token(_request("POST", "/signup", {"email": "dio@example.com", "password": "senha-forte"})["cookies"][0])
    created = _request("POST", "/conversations", cookie=token)
    conversation_id = json.loads(created["body"])["id"]

    response = _request(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "dano moral", "tribunal": "TJXX"},
        cookie=token,
    )

    assert response["statusCode"] == 400
    assert "TRT15" in json.loads(response["body"])["erro"]


def test_me_without_a_cookie_asks_for_login():
    response = _request("GET", "/me")

    assert response["statusCode"] == 401
    assert "Entre" in json.loads(response["body"])["erro"]


def test_cookie_header_is_httponly():
    header = cookie_header("segredo", secure=True)

    assert "HttpOnly" in header
    assert "Secure" in header
    assert header.startswith("tjsp_sessao=segredo;")


def _request(method: str, path: str, body: dict | None = None, cookie: str = "") -> dict:
    event = {
        "requestContext": {"http": {"method": method, "path": path}},
        "headers": {"cookie": f"tjsp_sessao={cookie}"} if cookie else {},
        "body": "" if body is None else json.dumps(body),
    }
    return handler(event, None)


def _token(cookie: str) -> str:
    return cookie.split(";", 1)[0].split("=", 1)[1]
