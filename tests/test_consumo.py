import json
from datetime import date

from tjsp_cjsg.billing import conceder_plano, registrar_mensagem, set_pagamento
from tjsp_cjsg.casos_de_uso.assinatura.consumo import hoje
from tjsp_cjsg.store import MemoryStore, get_store, set_store
from tests.apoio import criar_conta, pedir
from tests.test_escritorio import _Stripe, _conta, _escritorio, _membro


def setup_function():
    set_store(MemoryStore())
    set_pagamento(_Stripe())


def teardown_function():
    set_pagamento(None)


def _consumo(token: str) -> dict | None:
    resposta = pedir("GET", "/conta/consumo", cookie=token)
    assert resposta["statusCode"] == 200, resposta["body"]
    return json.loads(resposta["body"])["consumo"]


def test_each_message_counts_by_day_and_origin():
    token = criar_conta("pessoa@example.com")
    registrar_mensagem("pessoa@example.com")
    registrar_mensagem("pessoa@example.com")
    registrar_mensagem("pessoa@example.com", origem="ia")

    consumo = _consumo(token)

    assert consumo["usadas"] == 3
    assert consumo["detalhadas"] == 3
    assert consumo["origens"] == {"pagina": 2, "ia": 1}
    assert consumo["dias"][-1] == {"dia": hoje().isoformat(), "total": 3}
    assert "escritorio" not in consumo


def test_a_long_period_shows_the_last_thirty_days_without_a_forecast():
    token = criar_conta("pessoa@example.com")
    registrar_mensagem("pessoa@example.com")

    consumo = _consumo(token)

    assert consumo["mensal"] is False
    assert len(consumo["dias"]) == 30
    assert consumo["ritmo"] is None


def test_the_forecast_says_when_the_franchise_runs_out(monkeypatch):
    token = _conta("pessoa@example.com")
    conceder_plano(
        "pessoa@example.com",
        "profissional",
        customer_id="cus",
        subscription_id="sub",
        periodo_fim="2099-03-15T15:00:00+00:00",
        franquia=100,
    )
    perfil = get_store().get("USER#pessoa@example.com", "PROFILE")
    perfil["usadas"] = 50
    get_store().put(perfil)
    monkeypatch.setattr("tjsp_cjsg.casos_de_uso.assinatura.ler_consumo.hoje", lambda: date(2099, 2, 24))

    consumo = _consumo(token)

    assert consumo["inicio"] == "2099-02-15"
    assert consumo["mensal"] is True
    assert len(consumo["dias"]) == 10
    assert consumo["detalhadas"] == 0
    assert consumo["ritmo"] == {"porDia": 5.0, "previstas": 140, "acabaEm": "2099-03-06"}


def test_the_office_owner_sees_each_person_and_the_member_sees_only_himself():
    titular = _escritorio()
    membro = _membro(titular, "membro@example.com")
    registrar_mensagem("titular@example.com")
    registrar_mensagem("membro@example.com")
    registrar_mensagem("membro@example.com", origem="ia")

    do_titular = _consumo(titular)
    do_membro = _consumo(membro)

    assert do_titular["usadas"] == 3
    assert do_titular["escritorio"] == {
        "papel": "titular",
        "pessoas": [
            {"email": "titular@example.com", "total": 1, "titular": True},
            {"email": "membro@example.com", "total": 2, "titular": False},
        ],
        "fora": 0,
    }
    assert do_membro["usadas"] == 3
    assert do_membro["escritorio"] == {"papel": "membro", "voce": 2}


def test_who_left_the_office_is_counted_without_the_email():
    titular = _escritorio()
    _membro(titular, "membro@example.com")
    registrar_mensagem("membro@example.com")
    assert pedir("DELETE", "/escritorio/membros", {"email": "membro@example.com"}, cookie=titular)["statusCode"] == 200

    escritorio = _consumo(titular)["escritorio"]

    assert [pessoa["email"] for pessoa in escritorio["pessoas"]] == ["titular@example.com"]
    assert escritorio["fora"] == 1


def test_the_free_plan_has_consumption_and_without_a_session_401():
    token = _conta("pessoa@example.com")

    consumo = _consumo(token)

    assert consumo["mensagens"] == 10
    assert consumo["mensal"] is True
    assert pedir("GET", "/conta/consumo")["statusCode"] == 401


def test_deleting_the_account_deletes_the_consumption():
    token = criar_conta("pessoa@example.com")
    registrar_mensagem("pessoa@example.com")
    assert get_store().query_pk("USER#pessoa@example.com", "CONSUMO#")

    apagada = pedir("DELETE", "/conta", {"password": "senha-forte"}, cookie=token)

    assert apagada["statusCode"] == 204
    assert get_store().query_pk("USER#pessoa@example.com", "CONSUMO#") == []
