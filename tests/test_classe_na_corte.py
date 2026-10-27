from datetime import date
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from tjsp_cjsg.infra.busca.classes_da_corte import classe_da_corte
from tjsp_cjsg.infra.busca.pesquisa import SearchParams, search
from tests.test_esaj import FakeEsaj
from tests.test_tribunais import FakeTrt

TODAY = date(2026, 10, 23)
FIXTURE = Path(__file__).parent.joinpath("fixtures", "cjsg_page.html").read_text(encoding="utf-8")


def test_a_class_is_read_by_court():
    assert classe_da_corte("Agravo Petição", "TRT9") == "Agravo de Petição"
    assert classe_da_corte("recurso ordinário trabalhista", "TRT2") == "Recurso Ordinário Trabalhista"
    assert classe_da_corte("Apelação Cível", "TJAC") == "Apelação Cível"
    assert classe_da_corte("Agravo de Petição", "TJSP") == ""
    assert classe_da_corte("dissídio", "TRT22") == ""
    assert classe_da_corte("dissídio coletivo", "TRT15") == ""
    assert classe_da_corte("teste", "TRT9") == ""


def test_a_tjsp_class_named_with_linking_words_is_found():
    assert classe_da_corte("classe embargos declaracao civel", "TJSP") == "Embargos de Declaração Cível"
    assert classe_da_corte("Embargos Declaração Cível", "TJSP") == "Embargos de Declaração Cível"
    assert classe_da_corte("Mandado Segurança Cível", "TJSP") == "Mandado de Segurança Cível"
    assert classe_da_corte("banimento", "TJSP") == ""


def test_trt_filters_the_class_by_its_sigla():
    client = FakeTrt(200, {"quantidadeTotal": 0, "documentos": []})

    payload = search(
        SearchParams(ementa="horas extras", classe="Recurso Ordinário", tribunal="TRT2"),
        client=client,
        today=TODAY,
        sleeper=lambda _seconds: None,
    )
    termo = search(
        SearchParams(ementa="horas extras", classe="Embargos de Declaração", tribunal="TRT2"),
        client=client,
        today=TODAY,
        sleeper=lambda _seconds: None,
    )

    filtrada = parse_qs(urlparse(client.urls[0]).query)
    sem_sigla = parse_qs(urlparse(client.urls[1]).query)
    assert filtrada["classeProcesso"] == ["ROT,RORSum"]
    assert filtrada["texto"] == ['"horas extras"']
    assert payload["filtros"]["classe_nome"] == "Recurso Ordinário"
    assert "classeProcesso" not in sem_sigla
    assert "classe_nome" not in termo["filtros"]


def test_an_esaj_court_outside_tjsp_sends_the_national_class_code():
    pagina = "https://esaj.tjac.jus.br/cjsg/trocaDePagina.do?tipoDeDecisao=A&pagina=1"
    client = FakeEsaj({pagina: FIXTURE})

    payload = search(
        SearchParams(ementa="dano moral", classe="Apelação Cível", tribunal="TJAC"),
        client=client,
        today=TODAY,
        sleeper=lambda _seconds: None,
    )

    assert ("classesTreeSelection.values", "198") in client.fields
    assert payload["filtros"]["classe_nome"] == "Apelação Cível"
    assert payload["filtros"]["ementa"] == "dano moral"
