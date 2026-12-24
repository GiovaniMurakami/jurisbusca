import json
from datetime import datetime, timedelta, timezone

from tjsp_cjsg.chat import handler
from tjsp_cjsg.casos_de_uso.assinatura.gratis import conceder_gratis
from tjsp_cjsg.store import MemoryStore, get_store, set_store

from tests.apoio import pedir, token_do_cookie, token_do_email

PK = "PAINEL#CORTESIA"


def setup_function():
    set_store(MemoryStore())


def _link(token: str = "promo-abc", **extra) -> None:
    item = {
        "pk": PK,
        "sk": token,
        "nome": "Grupo OAB",
        "mensagens": 100,
        "validade": (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(timespec="seconds"),
        "limite": 0,
        "cadastros": 0,
        "ativo": True,
    }
    item.update(extra)
    get_store().put(item)


def _ler(token: str) -> dict:
    return handler(
        {"requestContext": {"http": {"method": "GET", "path": "/cortesia"}}, "queryStringParameters": {"token": token}, "headers": {}},
        None,
    )


def _cadastrar(email: str, cortesia: str) -> str:
    criado = pedir("POST", "/signup", {"email": email, "password": "senha-forte", "aceite": True, "cortesia": cortesia})
    assert criado["statusCode"] == 201
    return token_do_cookie(pedir("POST", "/confirmar", {"token": token_do_email()})["cookies"][0])


def _assinatura(token: str) -> dict:
    return json.loads(pedir("GET", "/me", cookie=token)["body"])["assinatura"]


def test_the_page_reads_how_many_messages_the_link_gives():
    _link()

    lido = _ler("promo-abc")
    ausente = _ler("nao-existe")

    assert lido["statusCode"] == 200
    assert json.loads(lido["body"])["mensagens"] == 100
    assert ausente["statusCode"] == 404


def test_an_account_from_the_link_opens_the_first_month_with_its_messages_once():
    _link()

    token = _cadastrar("promo@example.com", "promo-abc")
    assinatura = _assinatura(token)
    perfil = get_store().get("USER#promo@example.com", "PROFILE")

    assert assinatura["id"] == "gratis" and assinatura["mensagens"] == 100
    assert perfil["cortesia"] == "promo-abc" and "franquiaInicial" not in perfil
    assert get_store().get(PK, "promo-abc")["cadastros"] == 1

    perfil["periodoFim"] = "2020-01-01T00:00:00+00:00"
    renovado = conceder_gratis(get_store(), perfil)
    assert renovado["franquia"] == 10


def test_an_expired_disabled_or_full_link_signs_up_on_the_regular_free_plan():
    ontem = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat(timespec="seconds")
    _link("vencido", validade=ontem)
    _link("desligado", ativo=False)
    _link("cheio", limite=1, cadastros=1)
    _link("zerado", mensagens=0)
    _link("data-ruim", validade="amanha")

    for indice, token in enumerate(["vencido", "desligado", "cheio", "zerado", "data-ruim", "x" * 80, ""]):
        conta = _cadastrar(f"conta{indice}@example.com", token)
        assert _assinatura(conta)["mensagens"] == 10
        assert "cortesia" not in get_store().get(f"USER#conta{indice}@example.com", "PROFILE")
    assert get_store().get(PK, "cheio")["cadastros"] == 1


def test_the_link_without_a_date_still_counts_until_the_limit():
    _link("sem-data", validade="", limite=1)

    _cadastrar("primeira@example.com", "sem-data")
    segunda = _cadastrar("segunda@example.com", "sem-data")

    assert _assinatura(segunda)["mensagens"] == 10
    assert get_store().get(PK, "sem-data")["cadastros"] == 1
