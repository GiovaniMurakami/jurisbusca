from datetime import date
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

from tjsp_cjsg.parse import parse_page
from tjsp_cjsg.search import SearchError, SearchParams, search
from tjsp_cjsg.trt import PJE, search_trt

FIXTURE = Path(__file__).parent.joinpath("fixtures", "cjsg_page.html").read_text(encoding="utf-8")
TODAY = date(2026, 10, 23)
TJAC = "https://esaj.tjac.jus.br/cjsg"


class FakeEsaj:
    def __init__(self, pages: dict[str, str]) -> None:
        self.pages = pages
        self.gets: list[str] = []

    def post_form(self, url: str, fields: list[tuple[str, str]]) -> str:
        self.url = url
        self.fields = fields
        return "<html></html>"

    def get(self, url: str) -> str:
        self.gets.append(url)
        return self.pages[url]


class FakeTrt:
    def __init__(self, status: int, body: object) -> None:
        self.status = status
        self.body = body
        self.urls: list[str] = []

    def get_json(self, url: str) -> tuple[int, object]:
        self.urls.append(url)
        return self.status, self.body


def test_other_esaj_court_keeps_the_decision_on_its_own_host():
    pages = {
        f"{TJAC}/trocaDePagina.do?tipoDeDecisao=A&pagina=1": FIXTURE,
        f"{TJAC}/trocaDePagina.do?tipoDeDecisao=A&pagina=2": "<html></html>",
    }
    client = FakeEsaj(pages)

    payload = search(
        SearchParams(ementa="erro médico", tribunal="tjac"),
        client=client,
        today=TODAY,
        sleeper=lambda _seconds: None,
    )

    assert client.url == f"{TJAC}/resultadoCompleta.do"
    assert payload["fonte"] == f"{TJAC}/consultaCompleta.do"
    assert payload["filtros"]["tribunal"] == "TJAC"
    link = payload["decisoes"][0]["link"]
    assert link.startswith(f"{TJAC}/getArquivo.do?")
    assert "cdAcordao=17751757" in link
    assert "cdForo=0" in link
    assert "casChecked=true" in link
    assert ("classesTreeSelection.values", "") in client.fields


def test_class_code_stays_on_tjsp():
    with pytest.raises(SearchError, match="valem no TJSP"):
        search(
            SearchParams(ementa="dano moral", classe="Apelação", tribunal="TJMS"),
            today=TODAY,
            sleeper=lambda _seconds: None,
        )


def test_unknown_court_names_the_accepted_list():
    with pytest.raises(SearchError, match="TRT15"):
        search(SearchParams(ementa="dano moral", tribunal="TJRJ"), today=TODAY)


def test_tjac_total_uses_the_shorter_field_id():
    page = parse_page(
        '<input id="totalResultadoAba-A" type="hidden" value="72" />',
        base=TJAC,
    )

    assert page.total == 72


def test_trt15_returns_the_pje_process_link():
    client = FakeTrt(
        200,
        {
            "quantidadeTotal": 2,
            "documentos": [
                {
                    "numeroProcesso": "0010742-41.2019.5.15.0001",
                    "classeProcesso": "Recurso Ordinário Trabalhista",
                    "relator": "Nome do Relator",
                    "turma": "11ª Câmara",
                    "ementa": "<p>HORAS EXTRAS. O adicional é devido.</p>",
                    "idDocumentoAcordao": 99,
                    "dataJulgamento": "08/07/2020",
                    "dataJuntada": "09/07/2020",
                }
            ],
        },
    )

    payload = search_trt(
        SearchParams(ementa="horas extras", tribunal="TRT-15", inicio="01/01/2024", fim="31/01/2024"),
        client=client,
        today=TODAY,
        sleeper=lambda _seconds: None,
    )

    query = parse_qs(urlparse(client.urls[0]).query)
    assert query["tribunais"] == ["TRT15"]
    assert query["texto"] == ["horas extras"]
    assert query["pesquisaSomenteNasEmentas"] == ["true"]
    assert query["page"] == ["0"]
    assert query["size"] == ["10"]
    assert query["dataInicio"] == ["2024-01-01"]
    assert query["colecao"] == ["acordaos"]
    assert payload["filtros"]["tribunal"] == "TRT15"
    assert payload["resultados_por_pagina"] == 10
    assert "juntada" in payload["aviso"]
    decisao = payload["decisoes"][0]
    assert decisao["processo"] == "0010742-41.2019.5.15.0001"
    assert decisao["link"] == f"{PJE}0010742-41.2019.5.15.0001"
    assert decisao["orgao_julgador"] == "11ª Câmara"
    assert decisao["data_julgamento"] == "08/07/2020"
    assert "adicional" in decisao["ementa"]


def test_trt15_reports_the_rate_limit():
    client = FakeTrt(429, {"userMessage": "Too Many Requests"})

    with pytest.raises(SearchError, match="limitou"):
        search(
            SearchParams(ementa="horas extras", tribunal="TRT15"),
            client=client,
            today=TODAY,
            sleeper=lambda _seconds: None,
        )
