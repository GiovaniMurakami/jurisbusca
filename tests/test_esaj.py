from datetime import date
from pathlib import Path

import pytest

from tjsp_cjsg.chat import incluir_ementas
from tjsp_cjsg.parse import parse_decision, parse_page
from tjsp_cjsg.classes import resolve_classe
from tjsp_cjsg.search import SearchError, SearchParams, build_response, search, validate


FIXTURE = Path(__file__).parent.joinpath("fixtures", "cjsg_page.html").read_text(encoding="utf-8")


TODAY = date(2026, 10, 23)


def test_parse_real_page_keeps_each_decision():
    page = parse_page(FIXTURE)

    assert page.total == 12108
    assert len(page.decisoes) == 2
    first = page.decisoes[0]
    assert first.processo == "1015366-43.2020.8.26.0008"
    assert first.cd_acordao == "17751757"
    assert first.classe == "Apelação Cível"
    assert first.assunto == "Serviços de Saúde"
    assert first.relator == "Hertha Helena de Oliveira"
    assert first.comarca == "São Paulo"
    assert first.orgao_julgador == "2ª Câmara de Direito Privado"
    assert first.data_julgamento == "23/01/2024"
    assert first.data_publicacao == "04/04/2024"
    assert first.ementa.startswith("APELAÇÃO. ERRO MÉDICO.")
    assert "nexo causal" in first.ementa
    assert first.link.endswith("cdAcordao=17751757&cdForo=0&casChecked=true")
    assert page.decisoes[1].processo != first.processo


def test_parse_keeps_the_whole_ementa():
    body = "ROUBO MAJORADO. " + ("A palavra da vítima é firme e coerente. " * 40)
    block = f'<div class="mensagemSemFormatacao">{body}</div>'

    decisao = parse_decision(block)

    assert decisao.ementa == body.strip()
    assert decisao.ementa_truncada is False
    assert "…" not in decisao.ementa


def test_build_response_flags_a_broad_search():
    payload = build_response(SearchParams(livre="erro médico"), FIXTURE)

    assert payload["busca_ampla"] is True
    assert payload["total"] == 12108
    assert "12108" in payload["aviso"]
    assert "Não diga que a consulta encontrou 1" in payload["aviso"]
    assert "Cite somente as que ficaram" in payload["aviso"]
    assert len(payload["decisoes"]) == 1


def test_build_response_keeps_the_page_when_it_has_more_than_five():
    from tjsp_cjsg.parse import Decisao, Pagina

    def decisao(numero: int, classe: str = "Apelação Cível") -> Decisao:
        return Decisao(
            processo=f"100000{numero}-00.2024.8.26.0100",
            cd_acordao=str(numero),
            classe=classe,
            assunto="Dano moral",
            relator="Ana",
            comarca="Campinas" if numero % 2 else "São Paulo",
            orgao_julgador="1ª Câmara",
            data_julgamento=f"0{numero}/03/2024",
            data_publicacao="04/04/2024",
            ementa="ROUBO majorado. Dano moral. Recurso desprovido.",
            ementa_truncada=False,
            link=f"https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao={numero}&cdForo=0&casChecked=true",
        )

    payload = build_response(
        SearchParams(ementa="roubo"),
        "",
        parsed=Pagina(total=15, decisoes=tuple(decisao(numero) for numero in range(1, 9))),
    )

    assert payload["total"] == 15
    assert payload["busca_ampla"] is False
    assert len(payload["decisoes"]) == 8
    assert "15" in payload["aviso"]
    assert "Não diga que a consulta encontrou 8" in payload["aviso"]


def test_the_function_lists_every_decision_from_the_page():
    from tjsp_cjsg.casos_de_uso.consulta.resposta import _texto_da_consulta, incluir_ementas

    decisoes = [
        {
            "processo": f"100000{numero}-00.2024.8.26.0100",
            "classe": "Apelação Cível",
            "ementa": f"ROUBO {numero}. Dano moral.",
            "link": f"https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao={numero}&cdForo=0&casChecked=true",
        }
        for numero in range(1, 9)
    ]
    consulta = _texto_da_consulta({"total": 15, "decisoes": decisoes, "filtros": {}})
    texto = incluir_ementas(consulta, decisoes, total=15, mostradas=8)

    assert consulta.count("Processo:") == 8
    assert "1000008-00.2024.8.26.0100" in consulta
    assert texto.count("Processo:") == 8
    assert "ROUBO 8." in texto


def test_build_response_names_the_total_when_every_shown_decision_is_a_sample():
    payload = build_response(SearchParams(ementa="recurso"), FIXTURE)

    assert payload["total"] == 12108
    assert len(payload["decisoes"]) == 2
    assert "12108" in payload["aviso"]
    assert "A busca é ampla" in payload["aviso"]
    assert "Não diga que a consulta encontrou 2" in payload["aviso"]
    assert "amostra" in payload["aviso"]
    assert payload["decisoes"][0]["processo"] == "1015366-43.2020.8.26.0008"


def test_build_response_drops_ementas_outside_the_query():
    payload = build_response(SearchParams(livre="tráfico de entorpecentes"), FIXTURE)

    assert payload["decisoes"] == []
    assert "Não cite" in payload["aviso"]


def test_build_response_keeps_an_ementa_that_repeats_the_terms():
    payload = build_response(
        SearchParams(livre="erro médico olho operado errado olho bom"),
        FIXTURE,
    )

    assert payload["decisoes"]
    assert "médico" in payload["decisoes"][0]["ementa"].lower()
    assert "tráfico" not in payload["decisoes"][0]["ementa"].lower()


def test_not_and_or_do_not_require_every_word():
    from tjsp_cjsg.infra.busca.pesquisa import _content_terms, _ementa_has_terms, _relevant

    terms = _content_terms("embriaguez NÃO volante")
    assert terms == ["embriaguez"]
    assert _ementa_has_terms("Embriaguez sem direção.", terms)

    class Decisao:
        ementa = "Indenização por dano moral."

    kept, _omitted = _relevant([Decisao()], "dano moral OU dano material")
    assert kept


def test_resolve_classe_accepts_the_name_and_a_typo():
    assert resolve_classe("Apelação Criminal") == ("417", "Apelação Criminal")
    assert resolve_classe("apelcao criminal") == ("417", "Apelação Criminal")
    assert resolve_classe("417") == ("417", "Apelação Criminal")
    assert resolve_classe("") == ("", "")


def test_resolve_classe_keeps_a_short_term_out_of_the_class_catalog():
    with pytest.raises(SearchError, match="Não encontrei"):
        resolve_classe("dissídio")
    with pytest.raises(SearchError, match="Não encontrei"):
        resolve_classe("dissidio")


def test_resolve_classe_asks_for_a_code_when_the_name_is_ambiguous():
    with pytest.raises(SearchError, match="50002") as caught:
        resolve_classe("Agravo de Instrumento")

    assert "202" in str(caught.value)


def test_validate_rejects_an_unknown_class():
    with pytest.raises(SearchError, match="Não encontrei"):
        validate(SearchParams(livre="roubo", classe="xyzxyz"), today=TODAY)


def test_search_sends_the_class_code_and_keeps_the_ementa():
    page_one = "https://esaj.tjsp.jus.br/cjsg/trocaDePagina.do?tipoDeDecisao=A&pagina=1"
    page_two = "https://esaj.tjsp.jus.br/cjsg/trocaDePagina.do?tipoDeDecisao=A&pagina=2"
    client = FakeEsaj({page_one: FIXTURE, page_two: "<html></html>"})

    payload = search(
        SearchParams(ementa="roubo majorado por arma de fogo", classe="apelcao criminal"),
        client=client,
        today=TODAY,
        sleeper=lambda _seconds: None,
    )

    assert ("classesTreeSelection.values", "417") in client.fields
    assert payload["filtros"]["ementa"] == "roubo majorado por arma de fogo"
    assert payload["filtros"]["classe"] == "417"
    assert payload["filtros"]["classe_nome"] == "Apelação Criminal"


def test_validate_requires_a_search_term():
    with pytest.raises(SearchError, match="texto"):
        validate(SearchParams(), today=TODAY)


def test_validate_rejects_a_single_date():
    with pytest.raises(SearchError, match="inicio e fim"):
        validate(SearchParams(livre="dano moral", inicio="01/01/2024"), today=TODAY)


def test_validate_rejects_a_future_date():
    with pytest.raises(SearchError, match="futura"):
        validate(
            SearchParams(livre="dano moral", inicio="01/01/2027", fim="02/01/2027"),
            today=TODAY,
        )


def test_validate_rejects_an_inverted_range():
    with pytest.raises(SearchError, match="posterior"):
        validate(
            SearchParams(livre="dano moral", inicio="02/01/2024", fim="01/01/2024"),
            today=TODAY,
        )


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


def test_a_class_is_read_by_court():
    from tjsp_cjsg.infra.busca.classes import classe_da_corte

    assert classe_da_corte("Agravo Petição", "TRT9") == "Agravo de Petição"
    assert classe_da_corte("recurso ordinário trabalhista", "TRT2") == "Recurso Ordinário"
    assert classe_da_corte("Apelação Cível", "TJAC") == "Apelação Cível"
    assert classe_da_corte("Agravo de Petição", "TJSP") == ""
    assert classe_da_corte("dissídio", "TRT22") == ""
    assert classe_da_corte("dissídio coletivo", "TRT15") == ""
    assert classe_da_corte("teste", "TRT9") == ""


def test_a_tjsp_class_named_with_linking_words_is_found():
    from tjsp_cjsg.infra.busca.classes import classe_da_corte

    assert classe_da_corte("classe embargos declaracao civel", "TJSP") == "Embargos de Declaração Cível"
    assert classe_da_corte("Embargos Declaração Cível", "TJSP") == "Embargos de Declaração Cível"
    assert classe_da_corte("Mandado Segurança Cível", "TJSP") == "Mandado de Segurança Cível"
    assert classe_da_corte("banimento", "TJSP") == ""
