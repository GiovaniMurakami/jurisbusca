import json

from tjsp_cjsg.billing import registrar_mensagem, set_pagamento
from tjsp_cjsg.chat import handler
from tjsp_cjsg.store import MemoryStore, get_store, set_store

from apoio import criar_conta, pedir

ADMIN = "giovani.murakami07@gmail.com"


class _Stripe:
    def assinaturas(self, status: str) -> list[dict]:
        if status == "active":
            return [
                {
                    "metadata": {"plano": "profissional"},
                    "cancel_at_period_end": False,
                    "items": {"data": [{"quantity": 1, "price": {"unit_amount": 9900, "recurring": {"interval": "month"}}}]},
                },
                {
                    "metadata": {"plano": "escritorio"},
                    "cancel_at_period_end": True,
                    "items": {"data": [{"quantity": 3, "price": {"unit_amount": 8900, "recurring": {"interval": "month"}}}]},
                },
            ]
        return [{"canceled_at": 4_000_000_000}, {"canceled_at": 1}]


def setup_function():
    set_store(MemoryStore())
    set_pagamento(_Stripe())


def teardown_function():
    set_pagamento(None)


def test_the_site_counts_events_by_day_and_channel_without_who_visited():
    assert pedir("POST", "/eventos", {"evento": "visita", "canal": "instagram"})["statusCode"] == 204
    assert pedir("POST", "/eventos", {"evento": "visita", "canal": "instagram"})["statusCode"] == 204
    assert pedir("POST", "/eventos", {"evento": "comecar", "canal": "planeta"})["statusCode"] == 204
    recusado = pedir("POST", "/eventos", {"evento": "checkout"})

    itens = {item["sk"].split("#", 1)[1]: item["total"] for item in get_store().query_pk("METRICA")}

    assert itens == {"visita#instagram": 2, "comecar#outro": 1}
    assert recusado["statusCode"] == 400
    assert all(set(item) == {"pk", "sk", "total", "ttl"} for item in get_store().query_pk("METRICA"))


def test_only_the_admin_reads_the_panel():
    sessao = criar_conta("outra@example.com")

    sem_conta = pedir("GET", "/painel")
    recusado = pedir("GET", "/painel", cookie=sessao)

    assert sem_conta["statusCode"] == 401
    assert recusado["statusCode"] == 403


def test_the_panel_shows_the_funnel_usage_plans_and_revenue():
    admin = criar_conta(ADMIN)
    criar_conta("cliente@example.com")
    registrar_mensagem("cliente@example.com")
    pedir("POST", "/eventos", {"evento": "visita", "canal": "google"})
    pedir("POST", "/eventos", {"evento": "comecar", "canal": "google"})
    from tjsp_cjsg.composicao import casos

    casos.registrar_evento().executar("checkout", do_site=False)

    resposta = handler(
        {
            "requestContext": {"http": {"method": "GET", "path": "/painel"}},
            "headers": {"cookie": f"tjsp_sessao={admin}"},
            "queryStringParameters": {"dias": "7"},
            "body": "",
        },
        None,
    )
    painel = json.loads(resposta["body"])
    funil = {etapa["etapa"]: etapa["total"] for etapa in painel["funil"]}

    assert resposta["statusCode"] == 200
    assert painel["dias"] == 7 and len(painel["serie"]) == 7
    assert funil["Visitas à página inicial"] == 1
    assert funil["Cliques em Começar"] == 1
    assert funil["Cadastros"] == 2
    assert funil["E-mail confirmado"] == 2
    assert funil["Primeira mensagem"] == 1
    assert funil["Checkout aberto"] == 1
    assert painel["canais"] == {"google": 1}
    assert painel["totais"]["mensagens"] == 1
    assert painel["planos"] == {"teste": 2}
    assert painel["receita"]["mrrCentavos"] == 9900 + 3 * 8900
    assert painel["receita"]["ativas"] == 2
    assert painel["receita"]["cancelamentoAgendado"] == 1
    assert painel["receita"]["canceladasNoPeriodo"] == 1
    assert {conta["email"] for conta in painel["recentes"]} == {ADMIN, "cliente@example.com"}


def test_stripe_subscriptions_are_read_page_by_page(monkeypatch):
    from tjsp_cjsg.infra.stripe import cliente

    pedidos = []

    def falso(method, path, form=None, **_):
        pedidos.append(path)
        if "starting_after" in path:
            return {"data": [{"id": "sub_2"}], "has_more": False}
        return {"data": [{"id": "sub_1"}], "has_more": True}

    monkeypatch.setattr(cliente, "_stripe", falso)

    achadas = cliente.StripePagamento().assinaturas("active")

    assert [item["id"] for item in achadas] == ["sub_1", "sub_2"]
    assert "starting_after=sub_1" in pedidos[1]


def test_the_panel_still_answers_when_stripe_is_missing():
    set_pagamento(None)
    admin = criar_conta(ADMIN)

    resposta = pedir("GET", "/painel", cookie=admin)

    assert resposta["statusCode"] == 200
    assert "erro" in json.loads(resposta["body"])["receita"]
