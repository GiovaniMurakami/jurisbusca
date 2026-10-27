import json

import pytest

from tjsp_cjsg.casos_de_uso.conta.criar_conta_provisoria import CriarContaProvisoria
from tjsp_cjsg.dominio.erros import AuthError
from tjsp_cjsg.store import MemoryStore, get_store, set_store

from tests.apoio import criar_conta, pedir, token_do_cookie

EMAIL = "bypass@example.com"
PROVISORIA = "senha-provisoria"


def setup_function():
    set_store(MemoryStore())


def _provisoria() -> str:
    CriarContaProvisoria.criar(get_store()).executar(EMAIL, PROVISORIA, bypass=True)
    entrada = pedir("POST", "/login", {"email": EMAIL, "password": PROVISORIA})
    assert entrada["statusCode"] == 200, entrada["body"]
    assert json.loads(entrada["body"])["trocarSenha"] is True
    return token_do_cookie(entrada["cookies"][0])


def _me(token: str) -> dict:
    return json.loads(pedir("GET", "/me", cookie=token)["body"])


def test_a_provisional_account_only_reads_me_until_the_password_changes():
    token = _provisoria()

    me = _me(token)
    conversa = pedir("POST", "/conversations", cookie=token)
    lista = pedir("GET", "/conversations", cookie=token)

    assert me["trocarSenha"] is True
    assert me["assinatura"] is None
    assert conversa["statusCode"] == 403
    assert "senha provisória" in json.loads(conversa["body"])["erro"]
    assert lista["statusCode"] == 403


def test_changing_the_password_frees_the_account_and_closes_the_old_session():
    token = _provisoria()

    errada = pedir("POST", "/conta/senha", {"atual": "outra-senha", "nova": "senha-nova-forte"}, cookie=token)
    igual = pedir("POST", "/conta/senha", {"atual": PROVISORIA, "nova": PROVISORIA}, cookie=token)
    curta = pedir("POST", "/conta/senha", {"atual": PROVISORIA, "nova": "curta"}, cookie=token)
    trocada = pedir("POST", "/conta/senha", {"atual": PROVISORIA, "nova": "senha-nova-forte"}, cookie=token)

    assert errada["statusCode"] == 401
    assert igual["statusCode"] == 400
    assert curta["statusCode"] == 400
    assert trocada["statusCode"] == 200
    nova = token_do_cookie(trocada["cookies"][0])
    me = _me(nova)
    assert me["trocarSenha"] is False
    assert me["assinatura"]["id"] == "bypass"
    assert me["termos"]["aceito"] is False
    assert pedir("GET", "/me", cookie=token)["statusCode"] == 401
    assert pedir("POST", "/conta/termos", {"aceite": True}, cookie=nova)["statusCode"] == 204
    assert pedir("POST", "/conversations", cookie=nova)["statusCode"] == 201
    antiga = pedir("POST", "/login", {"email": EMAIL, "password": PROVISORIA})
    assert antiga["statusCode"] == 401
    assert json.loads(pedir("POST", "/login", {"email": EMAIL, "password": "senha-nova-forte"})["body"])["trocarSenha"] is False


def test_the_ai_connection_waits_for_the_new_password():
    token = _provisoria()

    resposta = pedir("POST", "/", {"pergunta": "danos morais em 2024"}, cookie=token)

    assert resposta["statusCode"] == 403


def test_an_existing_email_is_not_overwritten():
    criar_conta(EMAIL)

    with pytest.raises(AuthError) as erro:
        CriarContaProvisoria.criar(get_store()).executar(EMAIL, PROVISORIA, bypass=True)

    assert erro.value.status == 409
    assert get_store().get(f"USER#{EMAIL}", "PROFILE").get("plano") == "teste"


def test_a_regular_account_can_change_the_password_too():
    token = criar_conta("ana@example.com")

    trocada = pedir("POST", "/conta/senha", {"atual": "senha-forte", "nova": "outra-senha-forte"}, cookie=token)

    assert trocada["statusCode"] == 200
    assert pedir("POST", "/login", {"email": "ana@example.com", "password": "outra-senha-forte"})["statusCode"] == 200
