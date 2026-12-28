import hashlib
import hmac
import json
import time

from tjsp_cjsg.accounts import signup
from tjsp_cjsg.billing import (
    PLANOS,
    conceder_plano,
    listar_planos,
    set_pagamento,
    verificar_assinatura,
)
from tjsp_cjsg.chat import handler
from tjsp_cjsg.store import MemoryStore, set_store


class _Stripe:
    def __init__(self) -> None:
        self.checkout_email = ""

    def checkout(self, *, email: str, plano, retorno: str, customer_id: str, quantidade: int = 1, cupom: str | None = None) -> str:
        self.checkout_email = email
        self.cupom = cupom
        assert plano.id == "profissional"
        assert quantidade == 1
        assert retorno.startswith("https://")
        assert customer_id == ""
        return "https://checkout.stripe.com/c/pay/cs_teste"

    def evento(self, payload: bytes, signature: str) -> dict:
        assert signature == "assinatura-de-teste"
        return json.loads(payload)

    def assinatura(self, subscription_id: str) -> dict:
        return {
            "id": subscription_id,
            "status": "active",
            "current_period_end": 4102444800,
            "customer": "cus_teste",
        }

    def buscar(self, email: str) -> dict | None:
        return getattr(self, "encontrada", None)

    def definir_renovacao(self, subscription_id: str, manter: bool) -> dict:
        return {
            "id": subscription_id,
            "status": "active",
            "current_period_end": 4102444800,
            "customer": "cus_teste",
            "cancel_at_period_end": not manter,
            "metadata": {"plano": "teste", "email": "ana@example.com"},
        }


def setup_function():
    set_store(MemoryStore())
    set_pagamento(_Stripe())


def test_the_catalog_is_gratis_entrada_profissional_and_escritorio():
    planos = listar_planos()

    assert [item["id"] for item in planos] == ["gratis", "entrada", "profissional", "escritorio"]
    assert [item["preco"] for item in planos] == ["R$ 0,00", "R$ 39,00", "R$ 99,00", "R$ 89,00"]
    assert [item["mensagens"] for item in planos] == [10, 100, 400, 350]
    assert [item["gratuito"] for item in planos] == [True, False, False, False]
    assert planos[0]["mcp"] is False and planos[0]["peticao"] is False
    assert planos[1]["mcp"] is True and planos[1]["peticao"] is False
    assert planos[3]["por_usuario"] is True and planos[3]["minimo_usuarios"] == 3
    assert PLANOS["pro"].venda is False and PLANOS["pro"].publicado is True
    assert PLANOS["premium"].venda is False and PLANOS["premium"].mensagens is None
    assert PLANOS["teste"].venda is False
    assert PLANOS["teste"].mensagens == 15
    assert PLANOS["bypass"].publicado is False
    try:
        conceder_plano("ana@example.com", "bypass", customer_id="", subscription_id="", periodo_fim="2099-01-01T00:00:00+00:00")
    except ValueError as exc:
        assert "perfil" in str(exc)
    else:
        raise AssertionError("bypass must stay out of conceder_plano")


def test_bypass_cannot_be_bought_and_stripe_cannot_grant_it():
    token = _conta()
    refused = _request(
        "POST",
        "/assinatura/checkout",
        {"plano": "bypass", "retorno": "https://main.d34vbamn1fgnay.amplifyapp.com"},
        cookie=token,
    )
    granted = _request(
        "POST",
        "/stripe/webhook",
        {
            "id": "evt_bypass",
            "type": "checkout.session.completed",
            "data": {
                "object": {
                    "mode": "subscription",
                    "payment_status": "paid",
                    "client_reference_id": "ana@example.com",
                    "customer": "cus_bypass",
                    "subscription": "sub_bypass",
                    "metadata": {"plano": "bypass", "email": "ana@example.com"},
                }
            },
        },
        signature="assinatura-de-teste",
    )

    assert refused["statusCode"] == 400
    assert "não existe" in json.loads(refused["body"])["erro"]
    assert granted["statusCode"] == 200
    assert json.loads(_request("GET", "/me", cookie=token)["body"])["assinatura"]["id"] == "gratis"


def test_a_bypass_written_on_the_profile_sends_messages_and_survives_stripe():
    token = _conta()
    _gravar_bypass("ana@example.com")

    me = _request("GET", "/me", cookie=token)
    created = _request("POST", "/conversations", cookie=token)
    updated = _request(
        "POST",
        "/stripe/webhook",
        {
            "id": "evt_substitui",
            "type": "customer.subscription.updated",
            "data": {
                "object": {
                    "id": "sub_teste",
                    "status": "active",
                    "current_period_end": 4102444800,
                    "customer": "cus_teste",
                    "metadata": {"plano": "teste", "email": "ana@example.com"},
                }
            },
        },
        signature="assinatura-de-teste",
    )

    assinatura = json.loads(me["body"])["assinatura"]
    assert created["statusCode"] == 201
    assert updated["statusCode"] == 200
    assert assinatura["id"] == "bypass"
    assert assinatura["nome"] == "Bypass"
    assert assinatura["ilimitado"] is True
    assert assinatura["gerenciavel"] is False
    assert assinatura["preco"] == ""
    depois = json.loads(_request("GET", "/me", cookie=token)["body"])["assinatura"]
    assert depois["id"] == "bypass"


def _gravar_bypass(email: str) -> None:
    from tjsp_cjsg.store import get_store

    table = get_store()
    profile = table.get(f"USER#{email}", "PROFILE")
    profile["plano"] = "bypass"
    profile["franquia"] = "ilimitado"
    profile["periodoFim"] = "2099-01-01T00:00:00+00:00"
    table.put(profile)


def test_an_account_without_a_paid_plan_gets_the_free_month():
    token = _conta()

    assinatura = json.loads(_request("GET", "/me", cookie=token)["body"])["assinatura"]
    created = _request("POST", "/conversations", cookie=token)

    assert assinatura["id"] == "gratis"
    assert assinatura["nome"] == "Grátis"
    assert assinatura["mensagens"] == 10
    assert assinatura["gratuito"] is True
    assert assinatura["renova"] is True
    assert assinatura["gerenciavel"] is False
    assert assinatura["mcp"] is False and assinatura["peticao"] is False
    assert created["statusCode"] == 201


def test_checkout_uses_the_account_and_known_origin():
    token = _conta()

    response = _request(
        "POST",
        "/assinatura/checkout",
        {"plano": "profissional", "retorno": "https://main.d34vbamn1fgnay.amplifyapp.com"},
        cookie=token,
    )

    assert response["statusCode"] == 200
    assert json.loads(response["body"])["url"].startswith("https://checkout.stripe.com/")


def test_checkout_rejects_an_unknown_return_address():
    token = _conta()

    response = _request(
        "POST",
        "/assinatura/checkout",
        {"plano": "teste", "retorno": "https://exemplo.invalid"},
        cookie=token,
    )

    assert response["statusCode"] == 400


def test_webhook_activates_the_fifteen_message_plan():
    _conta()
    event = {
        "id": "evt_1",
        "type": "checkout.session.completed",
        "data": {
            "object": {
                "mode": "subscription",
                "payment_status": "paid",
                "client_reference_id": "ana@example.com",
                "customer": "cus_teste",
                "subscription": "sub_teste",
                "metadata": {"plano": "teste", "email": "ana@example.com"},
            }
        },
    }

    first = _request("POST", "/stripe/webhook", event, signature="assinatura-de-teste")
    second = _request("POST", "/stripe/webhook", event, signature="assinatura-de-teste")
    me = _request("GET", "/me", cookie=_token_of("ana@example.com"))

    assert first["statusCode"] == 200
    assert second["statusCode"] == 200
    assinatura = json.loads(me["body"])["assinatura"]
    assert assinatura["id"] == "teste"
    assert assinatura["ilimitado"] is False
    assert assinatura["mensagens"] == 15
    assert assinatura["usadas"] == 0


def test_an_unlimited_grant_lasts_until_the_period_changes():
    from datetime import datetime, timezone

    _conta()
    fim = datetime.fromtimestamp(4102444800, timezone.utc).isoformat(timespec="seconds")
    conceder_plano(
        "ana@example.com",
        "teste",
        customer_id="cus_teste",
        subscription_id="sub_teste",
        periodo_fim=fim,
        franquia="ilimitado",
    )
    mesmo = _request(
        "POST",
        "/stripe/webhook",
        {
            "id": "evt_mesmo",
            "type": "customer.subscription.updated",
            "data": {
                "object": {
                    "id": "sub_teste",
                    "status": "active",
                    "current_period_end": 4102444800,
                    "customer": "cus_teste",
                    "metadata": {"plano": "teste", "email": "ana@example.com"},
                }
            },
        },
        signature="assinatura-de-teste",
    )

    assert mesmo["statusCode"] == 200
    durante = json.loads(_request("GET", "/me", cookie=_token_of("ana@example.com"))["body"])["assinatura"]
    assert durante["ilimitado"] is True
    conceder_plano(
        "ana@example.com",
        "teste",
        customer_id="cus_teste",
        subscription_id="sub_teste",
        periodo_fim="2099-06-01T00:00:00+00:00",
    )
    seguinte = json.loads(_request("GET", "/me", cookie=_token_of("ana@example.com"))["body"])["assinatura"]
    assert seguinte["ilimitado"] is False
    assert seguinte["mensagens"] == 15


def test_a_finite_allowance_stops_the_next_message(monkeypatch):
    def busca(params, **_kwargs):
        return {
            "total": 1,
            "busca_ampla": False,
            "filtros": {"ementa": params.ementa},
            "decisoes": [
                {
                    "processo": "1000000-00.2024.8.26.0100",
                    "classe": "Apelação Cível",
                    "ementa": "DANO MORAL.",
                    "link": "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=1&cdForo=0",
                }
            ],
        }

    monkeypatch.setattr("tjsp_cjsg.chat.perguntar", lambda *a, **k: "não deveria ir ao modelo")
    monkeypatch.setattr("tjsp_cjsg.infra.api.leitura.search", busca)
    token = _conta()
    conceder_plano(
        "ana@example.com",
        "teste",
        customer_id="cus_teste",
        subscription_id="sub_teste",
        periodo_fim="2099-01-01T00:00:00+00:00",
        franquia=1,
    )
    conversation_id = json.loads(_request("POST", "/conversations", cookie=token)["body"])["id"]
    first = _request(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "danos morais em 2024"},
        cookie=token,
    )
    second = _request(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "erro médico em 2024"},
        cookie=token,
    )

    assert first["statusCode"] == 200
    assert json.loads(first["body"])["consumiuBusca"] is True
    assert second["statusCode"] == 402
    assert "acabaram" in json.loads(second["body"])["erro"]


def test_me_adopts_the_active_subscription():
    stripe = _Stripe()
    stripe.encontrada = {
        "id": "sub_teste",
        "status": "active",
        "current_period_end": 4102444800,
        "customer": "cus_teste",
        "cancel_at_period_end": False,
        "metadata": {"plano": "teste", "email": "ana@example.com"},
    }
    set_pagamento(stripe)
    token = _conta()

    me = _request("GET", "/me", cookie=token)

    assinatura = json.loads(me["body"])["assinatura"]
    assert assinatura["id"] == "teste"
    assert assinatura["preco"] == "R$ 1,00"
    assert assinatura["renova"] is True


def test_renewal_can_be_stopped_and_kept():
    token = _conta()
    conceder_plano(
        "ana@example.com",
        "teste",
        customer_id="cus_teste",
        subscription_id="sub_teste",
        periodo_fim="2099-01-01T00:00:00+00:00",
    )

    parado = _request("POST", "/assinatura/renovacao", {"manter": False}, cookie=token)
    mantido = _request("POST", "/assinatura/renovacao", {"manter": True}, cookie=token)

    assert json.loads(parado["body"])["assinatura"]["renova"] is False
    assert json.loads(mantido["body"])["assinatura"]["renova"] is True


def test_signature_accepts_the_stripe_header():
    payload = b'{"id":"evt_1"}'
    secret = "whsec_teste"
    stamp = str(int(time.time()))
    digest = hmac.new(secret.encode(), f"{stamp}.".encode() + payload, hashlib.sha256).hexdigest()

    event = verificar_assinatura(payload, f"t={stamp},v1={digest}", secret)

    assert event["id"] == "evt_1"


def test_signature_rejects_a_stale_stamp():
    payload = b"{}"
    try:
        verificar_assinatura(payload, "t=1,v1=abc", "whsec_teste", agora=10_000)
    except ValueError as exc:
        assert "expirou" in str(exc)
    else:
        raise AssertionError("expected an expired signature")


def _conta() -> str:
    from tjsp_cjsg.infra.ses.correio import memoria

    signup("ana@example.com", "senha-forte", aceite=True)
    handler(
        {
            "requestContext": {"http": {"method": "POST", "path": "/confirmar"}},
            "body": json.dumps({"token": memoria().ultimo_token()}),
        },
        None,
    )
    return _token_of("ana@example.com")


def _token_of(email: str) -> str:
    created = handler(
        {
            "requestContext": {"http": {"method": "POST", "path": "/login"}},
            "body": json.dumps({"email": email, "password": "senha-forte"}),
        },
        None,
    )
    return created["cookies"][0].split(";", 1)[0].split("=", 1)[1]


def _request(method: str, path: str, body: dict | None = None, cookie: str = "", signature: str = "") -> dict:
    headers = {}
    if cookie:
        headers["cookie"] = f"tjsp_sessao={cookie}"
    if signature:
        headers["stripe-signature"] = signature
    event = {
        "requestContext": {"http": {"method": method, "path": path}},
        "headers": headers,
        "body": "" if body is None else json.dumps(body),
    }
    return handler(event, None)
