"""Cupom de 90% no 1º mês só na primeira assinatura elegível."""

import json

from tjsp_cjsg.billing import conceder_plano, listar_planos, set_pagamento
from tjsp_cjsg.casos_de_uso.assinatura.desconto import elegivel_primeiro_mes
from tjsp_cjsg.store import MemoryStore, get_store, set_store

from tests.apoio import criar_conta, pedir


class _Stripe:
    def __init__(self) -> None:
        self.cupons: list[str | None] = []

    def checkout(self, *, email: str, plano, retorno: str, customer_id: str, quantidade: int = 1, cupom: str | None = None) -> str:
        del email, plano, retorno, customer_id, quantidade
        self.cupons.append(cupom)
        return "https://checkout.stripe.com/c/pay/cs_desconto"

    def evento(self, payload: bytes, signature: str) -> dict:
        del signature
        return json.loads(payload)

    def assinatura(self, subscription_id: str) -> dict:
        return {"id": subscription_id, "status": "active", "current_period_end": 4102444800, "customer": "cus"}

    def buscar(self, email: str) -> dict | None:
        del email
        return None

    def definir_renovacao(self, subscription_id: str, manter: bool) -> dict:
        del subscription_id, manter
        return {}

    def alterar_quantidade(self, subscription_id: str, quantidade: int) -> dict:
        del subscription_id, quantidade
        return {}

    def encerrar(self, customer_id: str) -> None:
        del customer_id


def setup_function():
    set_store(MemoryStore())
    set_pagamento(_Stripe())


def test_catalogo_expõe_preco_do_primeiro_mes_com_90_por_cento():
    planos = {item["id"]: item for item in listar_planos()}
    assert planos["entrada"]["descontoPrimeiroMes"] == 90
    assert planos["entrada"]["primeiroMesCentavos"] == 390
    assert planos["profissional"]["primeiroMesCentavos"] == 990
    assert "descontoPrimeiroMes" not in planos["gratis"]


def test_checkout_aplica_cupom_so_na_primeira_assinatura(monkeypatch):
    monkeypatch.setenv("STRIPE_FIRST_MONTH_90_COUPON_ID", "cupom_90_teste")
    stripe = _Stripe()
    set_pagamento(stripe)
    token = criar_conta("desconto@example.com")
    # criar_conta concede o plano teste; tira a marca paga para simular conta grátis elegível.
    perfil = get_store().get("USER#desconto@example.com", "PROFILE")
    perfil.pop("teveAssinaturaPaga", None)
    perfil["plano"] = "gratis"
    perfil["franquia"] = 10
    perfil.pop("stripeSubscriptionId", None)
    get_store().put(perfil)
    assert elegivel_primeiro_mes(perfil) is True

    aberto = pedir(
        "POST",
        "/assinatura/checkout",
        {"plano": "entrada", "retorno": "https://www.jurisbusca.com.br"},
        cookie=token,
    )
    assert aberto["statusCode"] == 200
    assert stripe.cupons == ["cupom_90_teste"]

    conceder_plano(
        "desconto@example.com",
        "entrada",
        customer_id="cus_novo",
        subscription_id="sub_novo",
        periodo_fim="2099-01-01T00:00:00+00:00",
    )
    perfil = get_store().get("USER#desconto@example.com", "PROFILE")
    assert perfil["teveAssinaturaPaga"] is True
    assert elegivel_primeiro_mes(perfil) is False

    # Volta ao grátis sem apagar a marca de já ter assinado.
    perfil["plano"] = "gratis"
    perfil["franquia"] = 10
    perfil.pop("stripeSubscriptionId", None)
    get_store().put(perfil)
    segundo = pedir(
        "POST",
        "/assinatura/checkout",
        {"plano": "entrada", "retorno": "https://www.jurisbusca.com.br"},
        cookie=token,
    )
    assert segundo["statusCode"] == 200
    assert stripe.cupons == ["cupom_90_teste", None]
