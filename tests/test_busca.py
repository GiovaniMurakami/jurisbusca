from datetime import date
from pathlib import Path

import pytest

from tjsp_cjsg.handler import handler
from tjsp_cjsg.search import SearchError, SearchParams, search


FIXTURE = Path(__file__).parent.joinpath("fixtures", "cjsg_page.html").read_text(encoding="utf-8")


TODAY = date(2026, 10, 23)


class FakeEsaj:
    def __init__(self, pages: dict[str, str], posted: str = "<html></html>") -> None:
        self.pages = pages
        self.posted = posted
        self.gets: list[str] = []

    def post_form(self, url: str, fields: list[tuple[str, str]]) -> str:
        self.fields = fields
        return self.posted

    def get(self, url: str) -> str:
        self.gets.append(url)
        return self.pages[url]


def test_search_retries_once_when_the_court_does_not_answer():
    page_one = "https://esaj.tjsp.jus.br/cjsg/trocaDePagina.do?tipoDeDecisao=A&pagina=1"
    interno = FakeEsaj({page_one: FIXTURE})
    pausas: list[int] = []

    class CaiUmaVez:
        def __init__(self) -> None:
            self.posts = 0

        def post_form(self, url: str, fields: list[tuple[str, str]]) -> str:
            self.posts += 1
            if self.posts == 1:
                raise SearchError("O e-SAJ não respondeu.")
            return interno.post_form(url, fields)

        def get(self, url: str) -> str:
            return interno.get(url)

    cliente = CaiUmaVez()
    payload = search(
        SearchParams(processo="1015366-43.2020.8.26.0008"),
        client=cliente,
        today=TODAY,
        sleeper=pausas.append,
    )

    assert pausas == [1]
    assert cliente.posts == 2
    assert payload["decisoes"][0]["processo"] == "1015366-43.2020.8.26.0008"


def test_search_does_not_retry_when_the_court_is_slow():
    class Lento:
        def __init__(self) -> None:
            self.posts = 0

        def post_form(self, url: str, fields: list[tuple[str, str]]) -> str:
            del url, fields
            self.posts += 1
            raise SearchError("O e-SAJ demorou para responder.")

        def get(self, url: str) -> str:
            raise AssertionError(url)

    cliente = Lento()
    pausas: list[int] = []
    with pytest.raises(SearchError, match="demorou"):
        search(SearchParams(ementa="dano moral"), client=cliente, today=TODAY, sleeper=pausas.append)

    assert cliente.posts == 1
    assert pausas == []


def test_search_does_not_retry_an_http_error():
    class Http:
        def __init__(self) -> None:
            self.posts = 0

        def post_form(self, url: str, fields: list[tuple[str, str]]) -> str:
            del url, fields
            self.posts += 1
            raise SearchError("O e-SAJ respondeu com HTTP 503.")

        def get(self, url: str) -> str:
            del url
            raise AssertionError("não chega no GET")

    cliente = Http()
    with pytest.raises(SearchError, match="HTTP 503"):
        search(
            SearchParams(processo="1015366-43.2020.8.26.0008"),
            client=cliente,
            today=TODAY,
            sleeper=lambda _seconds: None,
        )

    assert cliente.posts == 1


def test_search_reads_page_one_without_the_pause():
    page_one = "https://esaj.tjsp.jus.br/cjsg/trocaDePagina.do?tipoDeDecisao=A&pagina=1"
    page_two = "https://esaj.tjsp.jus.br/cjsg/trocaDePagina.do?tipoDeDecisao=A&pagina=2"
    client = FakeEsaj({page_one: FIXTURE, page_two: "<html>pagina 2</html>"})
    pauses: list[int] = []

    payload = search(
        SearchParams(processo="1015366-43.2020.8.26.0008"),
        client=client,
        today=TODAY,
        sleeper=pauses.append,
    )

    assert pauses == []
    assert client.gets == [page_one]
    assert payload["decisoes"][0]["processo"] == "1015366-43.2020.8.26.0008"
    assert any(value == '"erro médico"' for _name, value in client.fields) is False


def test_search_pauses_before_the_later_pages():
    page_two = "https://esaj.tjsp.jus.br/cjsg/trocaDePagina.do?tipoDeDecisao=A&pagina=2"
    page_three = "https://esaj.tjsp.jus.br/cjsg/trocaDePagina.do?tipoDeDecisao=A&pagina=3"
    client = FakeEsaj({page_two: FIXTURE, page_three: FIXTURE})
    pauses: list[int] = []

    search(
        SearchParams(processo="1015366-43.2020.8.26.0008", pagina=2),
        client=client,
        today=TODAY,
        sleeper=pauses.append,
    )

    assert pauses == [1]
    assert client.gets == [page_two]

    client = FakeEsaj({page_two: FIXTURE, page_three: FIXTURE})
    pauses = []
    search(
        SearchParams(processo="1015366-43.2020.8.26.0008", pagina=3),
        client=client,
        today=TODAY,
        sleeper=pauses.append,
    )

    assert pauses == [1, 1]
    assert client.gets == [page_two, page_three]


def test_search_quotes_the_free_text_when_asked():
    page_one = "https://esaj.tjsp.jus.br/cjsg/trocaDePagina.do?tipoDeDecisao=A&pagina=1"
    page_two = "https://esaj.tjsp.jus.br/cjsg/trocaDePagina.do?tipoDeDecisao=A&pagina=2"
    client = FakeEsaj({page_one: FIXTURE, page_two: "<html></html>"})

    search(
        SearchParams(livre="erro médico", aspas=True),
        client=client,
        today=TODAY,
        sleeper=lambda _seconds: None,
    )

    assert ("dados.buscaInteiroTeor", '"erro médico"') in client.fields


def test_search_keeps_a_plain_word_in_the_ementa():
    page_one = "https://esaj.tjac.jus.br/cjsg/trocaDePagina.do?tipoDeDecisao=A&pagina=1"
    page_two = "https://esaj.tjac.jus.br/cjsg/trocaDePagina.do?tipoDeDecisao=A&pagina=2"
    client = FakeEsaj({page_one: FIXTURE, page_two: "<html></html>"})

    payload = search(
        SearchParams(livre="teste", tribunal="TJAC"),
        client=client,
        today=TODAY,
        sleeper=lambda _seconds: None,
    )

    assert ("dados.buscaEmenta", "teste") in client.fields
    assert ("dados.buscaInteiroTeor", "") in client.fields
    assert ("dados.buscaInteiroTeor", "teste") not in client.fields
    assert payload["filtros"]["ementa"] == "teste"
    assert "livre" not in payload["filtros"]


def test_search_drops_unquoted_livre_when_the_ementa_is_set():
    page_one = "https://esaj.tjsp.jus.br/cjsg/trocaDePagina.do?tipoDeDecisao=A&pagina=1"
    page_two = "https://esaj.tjsp.jus.br/cjsg/trocaDePagina.do?tipoDeDecisao=A&pagina=2"
    client = FakeEsaj({page_one: FIXTURE, page_two: "<html></html>"})

    search(
        SearchParams(ementa="dano moral", livre="teste"),
        client=client,
        today=TODAY,
        sleeper=lambda _seconds: None,
    )

    assert ("dados.buscaEmenta", "dano moral") in client.fields
    assert ("dados.buscaInteiroTeor", "") in client.fields
    assert ("dados.buscaInteiroTeor", "teste") not in client.fields


def test_search_stops_when_the_page_is_a_captcha():
    page_one = "https://esaj.tjsp.jus.br/cjsg/trocaDePagina.do?tipoDeDecisao=A&pagina=1"
    page_two = "https://esaj.tjsp.jus.br/cjsg/trocaDePagina.do?tipoDeDecisao=A&pagina=2"
    blocked = "<html>please complete the recaptcha</html>"
    client = FakeEsaj({page_one: blocked, page_two: blocked}, posted=blocked)

    with pytest.raises(SearchError, match="captcha"):
        search(
            SearchParams(livre="dano moral"),
            client=client,
            today=TODAY,
            sleeper=lambda _seconds: None,
        )


def test_handler_returns_the_search_error_to_the_agent():
    assert handler({}, None) == {
        "erro": "Informe um texto em livre ou ementa, ou o número do processo."
    }


def test_handler_accepts_arguments_wrapped_by_the_gateway(monkeypatch):
    monkeypatch.setattr(
        "tjsp_cjsg.handler.search",
        lambda params: {"total": 1, "termo": params.livre},
    )

    payload = handler({"arguments": {"livre": "erro médico"}}, None)

    assert payload == {"total": 1, "termo": "erro médico"}


class _GatewayContext:
    def __init__(self, tool_name: str) -> None:
        self.client_context = type(
            "Client",
            (),
            {"custom": {"bedrockAgentCoreToolName": tool_name}},
        )()


def test_handler_reads_the_court_from_the_gateway_tool(monkeypatch):
    seen = {}

    def fake(params):
        seen["tribunal"] = params.tribunal
        return {"total": 0}

    monkeypatch.setattr("tjsp_cjsg.handler.search", fake)

    payload = handler(
        {"ementa": "dano moral", "tribunal": "TJSP"},
        _GatewayContext("tjsp-cjsg___buscar_tjba"),
    )

    assert payload == {"total": 0}
    assert seen["tribunal"] == "TJBA"


def test_handler_rejects_an_unknown_gateway_tool():
    payload = handler({"ementa": "dano moral"}, _GatewayContext("tjsp-cjsg___buscar_tjrj"))

    assert "buscar_tjsp" in payload["erro"]
    assert "buscar_trt15" in payload["erro"]


def test_each_readable_site_is_its_own_tool():
    from tjsp_cjsg.schema import FERRAMENTAS

    codigos = [ferramenta.codigo for ferramenta in FERRAMENTAS]
    assert codigos == [
        "TJSP",
        "TJAC",
        "TJAL",
        "TJAM",
        "TJMS",
        "TJBA",
        "TJDFT",
        "TJES",
        "TJPA",
        "TJSC",
        *[f"TRT{numero}" for numero in range(1, 25)],
    ]
    assert all("tribunal" not in ferramenta.esquema["properties"] for ferramenta in FERRAMENTAS)
    tjsp = next(ferramenta for ferramenta in FERRAMENTAS if ferramenta.codigo == "TJSP")
    tjdft = next(ferramenta for ferramenta in FERRAMENTAS if ferramenta.codigo == "TJDFT")
    trt = next(ferramenta for ferramenta in FERRAMENTAS if ferramenta.codigo == "TRT15")
    trt2 = next(ferramenta for ferramenta in FERRAMENTAS if ferramenta.codigo == "TRT2")
    assert "classe" in tjsp.esquema["properties"]
    assert "intervalo" in tjdft.descricao
    assert "inicio" in tjdft.esquema["properties"]
    tjes = next(ferramenta for ferramenta in FERRAMENTAS if ferramenta.codigo == "TJES")
    assert "juntada" in tjes.descricao
    assert "10" in trt.esquema["properties"]["pagina"]["description"]
    assert "juntada" in trt2.descricao
    assert trt2.nome == "buscar_trt2"
