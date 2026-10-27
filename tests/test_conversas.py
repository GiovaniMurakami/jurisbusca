import json

from tjsp_cjsg.store import MemoryStore, set_store

from tests.apoio import criar_conta, pedir


def setup_function():
    set_store(MemoryStore())


def test_archive_hides_the_conversation_until_it_is_restored(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    token = criar_conta("lia@example.com")
    conversation_id = json.loads(pedir("POST", "/conversations", cookie=token)["body"])["id"]

    archived = pedir("POST", f"/conversations/{conversation_id}/arquivo", {"arquivada": True}, cookie=token)
    listed = pedir("GET", "/conversations", cookie=token)
    stored = pedir("GET", "/conversations/arquivadas", cookie=token)

    assert archived["statusCode"] == 200
    assert json.loads(archived["body"])["arquivada"] is True
    assert json.loads(listed["body"])["conversas"] == []
    assert json.loads(stored["body"])["conversas"][0]["id"] == conversation_id

    restored = pedir("POST", f"/conversations/{conversation_id}/arquivo", {"arquivada": False}, cookie=token)
    back = pedir("GET", "/conversations", cookie=token)

    assert json.loads(restored["body"])["arquivada"] is False
    assert json.loads(back["body"])["conversas"][0]["id"] == conversation_id


def test_a_share_link_reads_the_thread_without_a_session(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    monkeypatch.setattr("tjsp_cjsg.chat.perguntar", lambda pergunta, sessao, documento="": "achei o julgado")
    token = criar_conta("nara@example.com")
    conversation_id = json.loads(pedir("POST", "/conversations", cookie=token)["body"])["id"]
    pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "por que a busca deu isso?"},
        cookie=token,
    )

    shared = pedir("POST", f"/conversations/{conversation_id}/compartilhar", cookie=token)
    again = pedir("POST", f"/conversations/{conversation_id}/compartilhar", cookie=token)
    link = json.loads(shared["body"])["token"]
    public = pedir("GET", f"/compartilhamentos/{link}")

    assert shared["statusCode"] == 200
    assert json.loads(again["body"])["token"] == link
    body = json.loads(public["body"])
    assert public["statusCode"] == 200
    assert body["titulo"] == "por que a busca deu isso?"
    assert body["mensagens"][1]["texto"] == "achei o julgado"
    assert "email" not in body

    pedir("DELETE", f"/conversations/{conversation_id}", cookie=token)
    missing = pedir("GET", f"/compartilhamentos/{link}")
    assert missing["statusCode"] == 404
