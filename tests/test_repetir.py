import json

from tjsp_cjsg.dominio.entidade.pedidos import repete, saudacao
from tjsp_cjsg.store import MemoryStore, set_store

from tests.apoio import criar_conta, pedir


def setup_function():
    set_store(MemoryStore())


def _conversa(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    buscas = []
    modelo = []

    def busca(params, **_kwargs):
        buscas.append(params)
        return {
            "total": 0,
            "busca_ampla": False,
            "filtros": {"ementa": params.ementa, "inicio": params.inicio, "fim": params.fim, "classe_nome": params.classe},
            "decisoes": [],
        }

    def responder(pergunta, sessao, documento=""):
        modelo.append(pergunta)
        return "Olá. Diga o tema e o período da pesquisa."

    monkeypatch.setattr("tjsp_cjsg.infra.api.leitura.search", busca)
    monkeypatch.setattr("tjsp_cjsg.chat.perguntar", responder)
    token = criar_conta("ana@example.com")
    conversa = json.loads(pedir("POST", "/conversations", cookie=token)["body"])["id"]

    def enviar(pergunta: str, recorte: dict | None = None) -> dict:
        corpo = {"pergunta": pergunta, **({"recorte": recorte} if recorte else {})}
        resposta = pedir("POST", f"/conversations/{conversa}/messages", corpo, cookie=token)
        assert resposta["statusCode"] == 200, resposta["body"]
        return json.loads(resposta["body"])

    return enviar, buscas, modelo


def test_the_repeat_button_keeps_the_theme_every_time(monkeypatch):
    enviar, buscas, _modelo = _conversa(monkeypatch)
    enviar("danos morais em 2024")
    enviar("Apelação Cível")
    for _ in range(3):
        enviar("Repetir a consulta", {"repetir": True})

    assert [busca.ementa for busca in buscas] == ["danos morais"] * 5
    assert [busca.classe for busca in buscas[1:]] == ["Apelação Cível"] * 4
    assert {(busca.inicio, busca.fim) for busca in buscas} == {("01/01/2024", "31/12/2024")}


def test_a_typed_repeat_keeps_the_theme(monkeypatch):
    enviar, buscas, _modelo = _conversa(monkeypatch)
    enviar("danos morais em 2024")
    enviar("repete a consulta")
    enviar("pesquisar de novo")
    enviar("repetir")

    assert [busca.ementa for busca in buscas] == ["danos morais"] * 4


def test_a_greeting_is_not_a_theme(monkeypatch):
    enviar, buscas, modelo = _conversa(monkeypatch)
    enviar("olá")
    seguinte = enviar("danos morais em 2024")

    assert len(modelo) == 1
    assert [busca.ementa for busca in buscas] == ["danos morais"]
    assert "olá" not in seguinte["mensagens"][-1]["texto"].lower()


def test_repeat_and_greeting_phrases():
    for frase in ("repetir a consulta", "repete a busca", "refaz a pesquisa", "repita a mesma consulta", "buscar novamente", "de novo"):
        assert repete(frase), frase
    for frase in ("recurso repetitivo", "tema repetitivo em 2024", "danos morais", "novo julgamento"):
        assert not repete(frase), frase
    for frase in ("ola", "oi", "oi, tudo bem?", "bom dia", "boa tarde!"):
        assert saudacao(frase), frase
    for frase in ("ola danos morais", "bom dia de trabalho perdido", "oi indenizacao"):
        assert not saudacao(frase), frase
