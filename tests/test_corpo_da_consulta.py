import json

import pytest

from tjsp_cjsg.billing import conceder_plano
from tjsp_cjsg.chat import handler as chat_handler
from tjsp_cjsg.chat import parse_body
from tjsp_cjsg.store import MemoryStore, set_store


def test_chat_rejects_an_empty_question():
    response = _chat({"pergunta": "  "}, cookie=_conta())

    assert response["statusCode"] == 400
    assert "pergunta" in json.loads(response["body"])["erro"]


def test_chat_requires_a_session(monkeypatch):
    called = []
    monkeypatch.setattr(
        "tjsp_cjsg.chat.perguntar",
        lambda pergunta, sessao, documento="": called.append(pergunta),
    )

    response = _chat({"pergunta": "erro médico", "sessao": "a" * 36})

    assert response["statusCode"] == 401
    assert "Entre" in json.loads(response["body"])["erro"]
    assert called == []


def test_chat_keeps_a_long_enough_session(monkeypatch):
    monkeypatch.setattr(
        "tjsp_cjsg.chat.perguntar",
        lambda pergunta, sessao, documento="": f"ok:{pergunta}",
    )
    sessao = "a" * 36

    response = _chat({"pergunta": "erro médico", "sessao": sessao}, cookie=_conta())

    body = json.loads(response["body"])
    assert response["statusCode"] == 200
    assert body["resposta"] == "ok:erro médico"
    assert body["sessao"] == sessao
    assert body["consumiuBusca"] is False


def test_chat_accepts_a_document_without_a_question(monkeypatch):
    monkeypatch.setattr(
        "tjsp_cjsg.chat.perguntar",
        lambda pergunta, sessao, documento="": documento[:12],
    )
    sessao = "b" * 36

    response = _chat({"documento": "erro médico hospitalar", "sessao": sessao}, cookie=_conta())

    assert response["statusCode"] == 200
    assert json.loads(response["body"])["resposta"] == "erro médico "


def test_parse_body_rejects_a_long_document():
    with pytest.raises(ValueError, match="12000"):
        parse_body({"body": json.dumps({"documento": "a" * 12001})})


def _conta() -> str:
    from tjsp_cjsg.infra.ses.correio import memoria

    set_store(MemoryStore())
    created = chat_handler(
        {
            "requestContext": {"http": {"method": "POST", "path": "/signup"}},
            "body": json.dumps({"email": "ana@example.com", "password": "senha-forte", "aceite": True}),
        },
        None,
    )
    assert created["statusCode"] == 201
    created = chat_handler(
        {
            "requestContext": {"http": {"method": "POST", "path": "/confirmar"}},
            "body": json.dumps({"token": memoria().ultimo_token()}),
        },
        None,
    )
    conceder_plano(
        "ana@example.com",
        "teste",
        customer_id="cus",
        subscription_id="sub",
        periodo_fim="2099-01-01T00:00:00+00:00",
    )
    return created["cookies"][0].split(";", 1)[0].split("=", 1)[1]


def _chat(body: dict, cookie: str = "") -> dict:
    headers = {"cookie": f"tjsp_sessao={cookie}"} if cookie else {}
    return chat_handler({"headers": headers, "body": json.dumps(body)}, None)


def test_parse_body_rejects_a_short_session():
    with pytest.raises(ValueError, match="33"):
        parse_body({"body": json.dumps({"pergunta": "tema", "sessao": "curta"})})
