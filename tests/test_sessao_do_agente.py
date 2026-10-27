import json

from tjsp_cjsg.billing import conceder_plano
from tjsp_cjsg.store import MemoryStore, set_store

from tests.apoio import criar_conta, pedir


def setup_function():
    set_store(MemoryStore())


def test_a_conversation_keeps_the_same_harness_session(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    sessions = []
    monkeypatch.setattr(
        "tjsp_cjsg.chat.perguntar",
        lambda pergunta, sessao, documento="": sessions.append(sessao) or f"achei {pergunta}",
    )
    token = criar_conta("bia@example.com")
    conceder_plano(
        "bia@example.com",
        "teste",
        customer_id="cus_teste",
        subscription_id="sub_teste",
        periodo_fim="2099-01-01T00:00:00+00:00",
    )
    created = pedir("POST", "/conversations", cookie=token)
    conversation_id = json.loads(created["body"])["id"]

    first = pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "por que a primeira busca ficou assim?"},
        cookie=token,
    )
    second = pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "por que a busca deu isso?"},
        cookie=token,
    )

    assert first["statusCode"] == 200
    assert sessions[0] == sessions[1]
    body = json.loads(second["body"])
    assert [item["papel"] for item in body["mensagens"]] == ["user", "assistant", "user", "assistant"]
    assert body["titulo"] == "por que a primeira busca ficou assim?"


def test_a_token_limit_without_decisions_is_retried_on_a_new_session(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    calls = []

    def responder(pergunta, sessao, documento=""):
        del pergunta, documento
        calls.append(sessao)
        if len(calls) == 1:
            raise RuntimeError("maximum token")
        return "A consulta encontrou 10 julgados."

    monkeypatch.setattr("tjsp_cjsg.chat.perguntar", responder)
    token = criar_conta("lia@example.com")
    conceder_plano(
        "lia@example.com",
        "teste",
        customer_id="cus_teste",
        subscription_id="sub_teste",
        periodo_fim="2099-01-01T00:00:00+00:00",
    )
    conversation_id = json.loads(pedir("POST", "/conversations", cookie=token)["body"])["id"]

    sent = pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "por que a busca deu isso?"},
        cookie=token,
    )

    assert sent["statusCode"] == 200
    assert calls[0] != calls[1]
    body = json.loads(sent["body"])
    assert "longa demais" not in json.dumps(body)
    assert "10 julgados" in body["mensagens"][-1]["texto"]


def test_a_second_token_failure_stays_out_of_the_history(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    calls = []

    def responder(pergunta, sessao, documento=""):
        del pergunta, documento
        calls.append(sessao)
        if len(calls) < 3:
            raise RuntimeError("maximum token")
        return "A consulta encontrou 4 julgados."

    monkeypatch.setattr("tjsp_cjsg.chat.perguntar", responder)
    token = criar_conta("rui@example.com")
    conceder_plano(
        "rui@example.com",
        "teste",
        customer_id="cus_teste",
        subscription_id="sub_teste",
        periodo_fim="2099-01-01T00:00:00+00:00",
    )
    conversation_id = json.loads(pedir("POST", "/conversations", cookie=token)["body"])["id"]

    failed = pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "por que a busca deu isso?"},
        cookie=token,
    )
    sent = pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "por que de novo?"},
        cookie=token,
    )

    assert failed["statusCode"] == 502
    assert "longa demais" in failed["body"]
    assert sent["statusCode"] == 200
    assert calls[0] != calls[1]
    assert calls[2] not in calls[:2]
    mensagens = json.loads(sent["body"])["mensagens"]
    assert [item["papel"] for item in mensagens] == ["user", "assistant"]
    assert "4 julgados" in mensagens[-1]["texto"]
