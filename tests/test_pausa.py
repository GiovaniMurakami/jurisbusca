"""Depois de um limite, uma recusa ou uma verificação, o tribunal fica em pausa para todos."""

from datetime import date
import io
import time
import urllib.error

import pytest

from tjsp_cjsg.infra.busca import pausa
from tjsp_cjsg.infra.busca.pesquisa import EsajClient
from tjsp_cjsg.search import SearchError, SearchParams, search
from tjsp_cjsg.store import MemoryStore

TODAY = date(2026, 10, 23)


@pytest.fixture
def tabela():
    loja = MemoryStore()
    pausa.usar(loja)
    yield loja
    pausa.usar(None)


class FakeTrt:
    def __init__(self, status: int, body: object) -> None:
        self.status = status
        self.body = body
        self.urls: list[str] = []

    def get_json(self, url: str) -> tuple[int, object]:
        self.urls.append(url)
        return self.status, self.body


class FakeEsaj:
    def __init__(self, erro: SearchError) -> None:
        self.erro = erro
        self.chamadas = 0

    def post_form(self, url: str, fields: list[tuple[str, str]]) -> str:
        del url, fields
        self.chamadas += 1
        raise self.erro

    def get(self, url: str) -> str:
        del url
        raise AssertionError("a página não deveria ser lida")


def _buscar(tribunal: str, client) -> dict:
    return search(
        SearchParams(ementa="horas extras", tribunal=tribunal),
        client=client,
        today=TODAY,
        sleeper=lambda _seconds: None,
    )


def test_a_rate_limit_pauses_every_trt(tabela, capsys):
    with pytest.raises(SearchError, match="limitou"):
        _buscar("TRT15", FakeTrt(429, {"userMessage": "Too Many Requests"}))

    seguinte = FakeTrt(200, {"quantidadeTotal": 0, "documentos": []})
    with pytest.raises(SearchError, match="em pausa"):
        _buscar("TRT2", seguinte)

    assert seguinte.urls == []
    item = tabela.get("PAUSA#TRT", "PAUSA")
    assert item["tipo"] == "limite"
    assert item["tribunal"] == "TRT15"
    saida = capsys.readouterr().out
    assert '"Bloqueios": 1' in saida
    assert '"estagio": "production"' in saida
    assert '"tipo": "pausa"' in saida


def test_the_pause_ends_after_ten_minutes(tabela):
    agora = time.time()
    pausa.pausar("TJSP", "recusa", agora=agora)

    assert "em pausa" in pausa.pausada("TJSP", agora=agora + 60)
    assert pausa.pausada("TJSP", agora=agora + pausa.PAUSA_SEGUNDOS + 1) == ""
    assert pausa.pausada("TJAC", agora=agora + 60) == ""


def test_esaj_refusal_pauses_only_that_court(tabela):
    with pytest.raises(SearchError, match="recusou"):
        _buscar("TJSP", FakeEsaj(SearchError("O e-SAJ recusou a consulta automática.")))

    with pytest.raises(SearchError, match="em pausa"):
        _buscar("TJSP", FakeEsaj(SearchError("não deveria chegar")))
    assert pausa.pausada("TJAC") == ""


def test_a_timeout_does_not_pause(tabela):
    with pytest.raises(SearchError, match="demorou"):
        _buscar("TJSP", FakeEsaj(SearchError("O e-SAJ demorou para responder.")))

    assert tabela.get("PAUSA#TJSP", "PAUSA") is None


def test_a_court_already_behind_captcha_does_not_raise_the_alarm(tabela, capsys):
    with pytest.raises(SearchError, match="TJMG"):
        search(SearchParams(ementa="dano moral", tribunal="TJMG"), today=TODAY)

    assert tabela.get("PAUSA#TJMG", "PAUSA") is None
    assert "Bloqueios" not in capsys.readouterr().out


def test_esaj_maps_429_and_403_to_the_blocking_messages():
    def cliente(codigo: int) -> EsajClient:
        http = EsajClient(user_agent="teste")

        class Abridor:
            def open(self, request, timeout):
                del timeout
                raise urllib.error.HTTPError(request.full_url, codigo, "erro", {}, io.BytesIO(b""))

        http._opener = Abridor()
        return http

    with pytest.raises(SearchError, match="limitou"):
        cliente(429).get("https://esaj.tjsp.jus.br/cjsg/consultaCompleta.do")
    with pytest.raises(SearchError, match="recusou"):
        cliente(403).get("https://esaj.tjsp.jus.br/cjsg/consultaCompleta.do")
    with pytest.raises(SearchError, match="HTTP 500"):
        cliente(500).get("https://esaj.tjsp.jus.br/cjsg/consultaCompleta.do")


def test_without_a_table_the_search_has_no_pause(monkeypatch):
    monkeypatch.delenv("TABLE_NAME", raising=False)
    pausa.usar(None)

    pausa.pausar("TJSP", "limite")

    assert pausa.pausada("TJSP") == ""


def test_the_function_table_holds_the_pause(monkeypatch):
    from tjsp_cjsg.store import set_store

    loja = MemoryStore()
    monkeypatch.setenv("TABLE_NAME", "tjsp-jurisprudencia")
    pausa.usar(None)
    set_store(loja)
    try:
        pausa.pausar("TRT22", "verificacao")
        assert loja.get("PAUSA#TRT", "PAUSA")["tipo"] == "verificacao"
        assert "dos TRTs" in pausa.pausada("TRT3")
    finally:
        set_store(None)


def test_a_broken_table_does_not_stop_the_search():
    class Quebrada:
        def get(self, pk, sk):
            raise RuntimeError("dynamodb fora")

        def put(self, item, *, if_absent=False):
            raise RuntimeError("dynamodb fora")

    pausa.usar(Quebrada())
    try:
        pausa.pausar("TJSP", "limite")
        assert pausa.pausada("TJSP") == ""
    finally:
        pausa.usar(None)


def test_the_user_agent_carries_the_site_when_no_contact_is_set(monkeypatch):
    from tjsp_cjsg.infra.busca.estados import EstadoClient
    from tjsp_cjsg.infra.busca.trt import TrtClient

    monkeypatch.delenv("TJSP_CONTACT", raising=False)

    for agente in (EsajClient().user_agent, EstadoClient().user_agent, TrtClient().user_agent):
        assert "https://www.jurisbusca.com.br" in agente
        assert "consulta-pontual" not in agente
