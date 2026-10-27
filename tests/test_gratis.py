import json
from datetime import datetime, timezone

from tjsp_cjsg.billing import get_pagamento, registrar_mensagem, set_pagamento
from tjsp_cjsg.casos_de_uso.assinatura.gratis import mes_seguinte
from tjsp_cjsg.chat import handler
from tjsp_cjsg.store import MemoryStore, get_store, set_store
from tests.apoio import pedir
from tests.test_escritorio import _Stripe, _conta

ORIGEM = "https://main.d34vbamn1fgnay.amplifyapp.com"


class _StripeComAssinatura(_Stripe):
    def __init__(self) -> None:
        super().__init__()
        self.ativa: dict | None = None

    def buscar(self, email: str) -> dict | None:
        return self.ativa


def setup_function():
    set_store(MemoryStore())
    set_pagamento(_StripeComAssinatura())


def teardown_function():
    set_pagamento(None)


def _assinatura(token: str) -> dict:
    return json.loads(pedir("GET", "/me", cookie=token)["body"])["assinatura"]


def _perfil(email: str = "ana@example.com") -> dict:
    return get_store().get(f"USER#{email}", "PROFILE")


def _profissional(status: str = "active") -> dict:
    return {
        "id": "sub_pro",
        "status": status,
        "current_period_end": 4102444800,
        "customer": "cus_ana",
        "metadata": {"plano": "profissional", "email": "ana@example.com"},
        "items": {"data": [{"id": "si_1", "quantity": 1}]},
    }


def _webhook(sub: dict) -> dict:
    evento = {"id": f"evt_{sub['status']}", "type": "customer.subscription.updated", "data": {"object": sub}}
    return handler(
        {
            "requestContext": {"http": {"method": "POST", "path": "/stripe/webhook"}},
            "headers": {"stripe-signature": "assinatura-de-teste"},
            "body": json.dumps(evento),
        },
        None,
    )


def test_the_eleventh_free_message_asks_for_a_plan():
    token = _conta("ana@example.com")
    _assinatura(token)
    for _ in range(10):
        registrar_mensagem("ana@example.com")

    criada = pedir("POST", "/conversations", cookie=token)

    assert criada["statusCode"] == 402
    assert "10 mensagens grátis deste mês acabaram" in json.loads(criada["body"])["erro"]


def test_the_free_month_renews_on_the_same_day_with_a_new_franchise():
    token = _conta("ana@example.com")
    _assinatura(token)
    perfil = _perfil()
    perfil["periodoFim"] = "2026-01-31T12:00:00+00:00"
    perfil["usadas"] = 10
    get_store().put(perfil)

    assinatura = _assinatura(token)

    fim = datetime.fromisoformat(assinatura["ate"])
    assert assinatura["id"] == "gratis"
    assert assinatura["usadas"] == 0
    assert fim > datetime.now(timezone.utc)
    assert fim.hour == 12


def test_the_next_month_keeps_the_day_or_the_last_day_of_the_month():
    assert mes_seguinte(datetime(2027, 1, 31, tzinfo=timezone.utc)).date().isoformat() == "2027-02-28"
    assert mes_seguinte(datetime(2027, 12, 15, tzinfo=timezone.utc)).date().isoformat() == "2028-01-15"


def test_the_free_plan_cannot_be_bought():
    token = _conta("ana@example.com")

    recusado = pedir("POST", "/assinatura/checkout", {"plano": "gratis", "retorno": ORIGEM}, cookie=token)

    assert recusado["statusCode"] == 400


def test_a_paid_subscription_replaces_the_free_plan_and_an_incomplete_one_does_not_erase_it():
    token = _conta("ana@example.com")
    _assinatura(token)
    registrar_mensagem("ana@example.com")

    incompleta = _webhook(_profissional("incomplete"))
    ainda = _assinatura(token)
    paga = _webhook(_profissional("active"))
    depois = _assinatura(token)

    assert incompleta["statusCode"] == 200
    assert ainda["id"] == "gratis" and ainda["usadas"] == 1
    assert paga["statusCode"] == 200
    assert depois["id"] == "profissional"
    assert depois["usadas"] == 0
    assert depois["mensagens"] == 400


def test_the_checkout_return_syncs_the_paid_plan_without_the_webhook():
    token = _conta("ana@example.com")
    assert _assinatura(token)["id"] == "gratis"
    get_pagamento().ativa = _profissional("active")

    sincronizada = pedir("POST", "/assinatura/sincronizar", cookie=token)

    assert sincronizada["statusCode"] == 200
    assert json.loads(sincronizada["body"])["assinatura"]["id"] == "profissional"
    assert pedir("POST", "/assinatura/sincronizar")["statusCode"] == 401


def test_a_canceled_paid_plan_falls_back_to_the_free_plan():
    token = _conta("ana@example.com")
    _webhook(_profissional("active"))
    assert _assinatura(token)["id"] == "profissional"

    _webhook(_profissional("canceled"))

    assert _assinatura(token)["id"] == "gratis"
