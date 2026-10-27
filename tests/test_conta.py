import json

from tjsp_cjsg.accounts import cookie_header
from tjsp_cjsg.billing import conceder_plano
from tjsp_cjsg.store import MemoryStore, set_store

from tests.apoio import criar_conta, pedir, token_do_cookie, token_do_email


def setup_function():
    set_store(MemoryStore())


def test_login_sets_an_httponly_cookie(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "true")
    created = pedir("POST", "/signup", {"email": "ana@example.com", "password": "senha-forte", "aceite": True})

    assert created["statusCode"] == 201
    assert created.get("cookies") in (None, [])
    assert json.loads(created["body"])["confirmacao"] == "enviada"
    bloqueado = pedir("POST", "/login", {"email": "ana@example.com", "password": "senha-forte"})
    assert bloqueado["statusCode"] == 403

    confirmado = pedir("POST", "/confirmar", {"token": token_do_email()})
    cookie = confirmado["cookies"][0]
    assert cookie.startswith("tjsp_sessao=")
    assert "HttpOnly" in cookie
    assert "Secure" in cookie
    assert "SameSite=Lax" in cookie
    assert "tjsp_sessao=" + token_do_cookie(cookie) not in confirmado["body"]

    me = pedir("GET", "/me", cookie=token_do_cookie(cookie))
    assert me["statusCode"] == 200
    assert json.loads(me["body"])["email"] == "ana@example.com"


def test_me_without_a_cookie_asks_for_login():
    response = pedir("GET", "/me")

    assert response["statusCode"] == 401
    assert "Entre" in json.loads(response["body"])["erro"]


def test_cookie_header_is_httponly():
    header = cookie_header("segredo", secure=True)

    assert "HttpOnly" in header
    assert "Secure" in header
    assert header.startswith("tjsp_sessao=segredo;")


def test_signup_stays_closed_when_registration_is_shut(monkeypatch):
    monkeypatch.setenv("CADASTRO_ABERTO", "false")

    response = pedir(
        "POST",
        "/signup",
        {"email": "nova@example.com", "password": "senha-forte", "aceite": True},
    )

    assert response["statusCode"] == 403
    assert json.loads(response["body"])["erro"] == "O cadastro está fechado no momento."


def test_signup_without_acceptance_is_refused():
    recusado = pedir("POST", "/signup", {"email": "sem@example.com", "password": "senha-forte"})
    termos = pedir("GET", "/termos")

    assert recusado["statusCode"] == 400
    assert "termos" in json.loads(recusado["body"])["erro"]
    publicado = json.loads(termos["body"])
    assert publicado["versao"] == "2026-10-25"
    assert "@" in publicado["contato"]


def test_an_existing_account_accepts_before_the_next_message():
    from tjsp_cjsg.store import get_store

    token = criar_conta("velha@example.com")
    conceder_plano(
        "velha@example.com",
        "teste",
        customer_id="cus",
        subscription_id="sub",
        periodo_fim="2099-01-01T00:00:00+00:00",
    )
    conversation_id = json.loads(pedir("POST", "/conversations", cookie=token)["body"])["id"]
    perfil = get_store().get("USER#velha@example.com", "PROFILE")
    perfil.pop("termosVersao")
    perfil.pop("termosAceitosEm")
    get_store().put(perfil)

    bloqueada = pedir("POST", "/conversations", cookie=token)
    mensagem = pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "dano moral"},
        cookie=token,
    )
    legado = pedir("POST", "/", {"pergunta": "dano moral"}, cookie=token)
    checkout = pedir(
        "POST",
        "/assinatura/checkout",
        {"plano": "teste", "retorno": "https://main.d34vbamn1fgnay.amplifyapp.com"},
        cookie=token,
    )
    sem_aceite = pedir("POST", "/conta/termos", {"aceite": False}, cookie=token)
    aceite = pedir("POST", "/conta/termos", {"aceite": True}, cookie=token)
    criada = pedir("POST", "/conversations", cookie=token)

    assert bloqueada["statusCode"] == 403
    assert mensagem["statusCode"] == 403
    assert legado["statusCode"] == 403
    assert checkout["statusCode"] == 403
    assert sem_aceite["statusCode"] == 400
    assert aceite["statusCode"] == 204
    assert criada["statusCode"] == 201
    assert json.loads(pedir("GET", "/me", cookie=token)["body"])["termos"]["aceito"] is True


def test_deleting_the_account_removes_the_thread_the_link_and_the_stripe_customer():
    from tjsp_cjsg.billing import set_pagamento
    from tjsp_cjsg.store import get_store

    class _Pagamento:
        def __init__(self) -> None:
            self.cliente = ""
            self.falha = False

        def encerrar(self, customer_id: str) -> None:
            if self.falha:
                raise ValueError("Não foi possível falar com o Stripe.")
            self.cliente = customer_id

    pagamento = _Pagamento()
    set_pagamento(pagamento)
    try:
        token = criar_conta("apaga@example.com")
        outro = token_do_cookie(
            pedir("POST", "/login", {"email": "apaga@example.com", "password": "senha-forte"})["cookies"][0]
        )
        conversation_id = json.loads(pedir("POST", "/conversations", cookie=token)["body"])["id"]
        link = json.loads(
            pedir("POST", f"/conversations/{conversation_id}/compartilhar", cookie=token)["body"]
        )["token"]
        errada = pedir("DELETE", "/conta", {"password": "senha-errada"}, cookie=token)
        pagamento.falha = True
        falha = pedir("DELETE", "/conta", {"password": "senha-forte"}, cookie=token)
        ainda = pedir("GET", "/me", cookie=token)
        pagamento.falha = False
        apagada = pedir("DELETE", "/conta", {"password": "senha-forte"}, cookie=token)

        assert errada["statusCode"] == 401
        assert falha["statusCode"] == 502
        assert "continua" in json.loads(falha["body"])["erro"]
        assert ainda["statusCode"] == 200
        assert pedir("GET", "/me", cookie=token)["statusCode"] == 401
        assert pedir("GET", "/me", cookie=outro)["statusCode"] == 401
        assert pedir("GET", f"/compartilhamentos/{link}")["statusCode"] == 404
        assert apagada["statusCode"] == 204
        assert pagamento.cliente == "cus"
        assert get_store().get("USER#apaga@example.com", "PROFILE") is None
    finally:
        set_pagamento(None)
