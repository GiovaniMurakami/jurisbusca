from datetime import date
import json
from pathlib import Path

import pytest

from tjsp_cjsg.billing import conceder_plano
from tjsp_cjsg.chat import handler as chat_handler
from tjsp_cjsg.chat import erro_publico, incluir_ementas, mensagem, parse_body, perguntar
from tjsp_cjsg.handler import handler
from tjsp_cjsg.parse import parse_decision, parse_page
from tjsp_cjsg.classes import resolve_classe
from tjsp_cjsg.search import SearchError, SearchParams, build_response, search, validate
from tjsp_cjsg.store import MemoryStore, set_store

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
    assert body == {"resposta": "ok:erro médico", "sessao": sessao}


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


def test_incluir_ementas_places_the_summary_under_the_cited_case():
    texto = incluir_ementas(
        "Processo: 1502066-95.2024.8.26.0628\nClasse: Apelação Criminal",
        [
            {
                "processo": "1502066-95.2024.8.26.0628",
                "ementa": "APELAÇÃO CRIMINAL. Roubo tentado. Condenação mantida.",
                "link": "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=1&cdForo=0&casChecked=true",
            }
        ],
    )

    linhas = texto.split("\n")
    assert linhas[1].startswith("Ementa: APELAÇÃO CRIMINAL.")
    assert "Condenação mantida." in linhas[1]


def test_incluir_ementas_keeps_a_summary_already_present():
    ementa = "APELAÇÃO CRIMINAL. Roubo tentado."
    texto = incluir_ementas(
        f"Processo: 1\nEmenta: {ementa}",
        [{"processo": "1", "ementa": ementa}],
    )

    assert texto.count("Roubo tentado.") == 1


def test_incluir_ementas_keeps_the_long_text_on_one_line_after_the_summary():
    resumo = "DIREITO PENAL. APELAÇÃO CRIMINAL. Embriaguez ao volante."
    corpo = "1. CASO EM EXAME: " + ("Apelação criminal interposta pelo réu. " * 30)
    ementa = f"{resumo} {corpo}"
    texto = incluir_ementas(
        f"Processo: 0002026-05.2016.8.01.0002\nEmenta: {resumo}\n{corpo}",
        [{"processo": "0002026-05.2016.8.01.0002", "ementa": ementa}],
    )

    linhas = [linha for linha in texto.split("\n") if linha.startswith("Ementa:")]
    assert linhas == ["Ementa: " + " ".join(ementa.split())]
    assert texto.count("CASO EM EXAME") == 1


def _ementa_longa(processo: str, abertura: str) -> str:
    miolo = "Texto da ementa repetido para ficar longo. " * 12
    return (
        f"{abertura} {miolo}"
        f"(TJSP; Apelação {processo}; Relator (a): Nome; "
        f"Órgão Julgador: 1ª Câmara; Data do Julgamento: 23/10/2026)"
    )


def test_incluir_ementas_keeps_each_summary_with_its_case():
    primeira = _ementa_longa(
        "1532139-23.2023.8.26.0228",
        "APELAÇÃO CRIMINAL. DIREÇÃO DE VEÍCULO. 3. RECURSO IMPROVIDO.",
    )
    segunda = _ementa_longa(
        "1145600-02.2025.8.26.0053",
        "Apelação Cível. Direito Processual Civil. Concurso público.",
    )
    texto = incluir_ementas(
        "\n".join(
            [
                "Processo: 1532139-23.2023.8.26.0228",
                "Ementa: APELAÇÃO CRIMINAL.",
                primeira,
                "**Classe:** Apelação Criminal **Órgão Julgador:** 14ª Câmara de Direito Criminal",
                "",
                "Processo: 1145600-02.2025.8.26.0053",
                "Ementa: Apelação Cível.",
                segunda,
                "Classe: Apelação Cível",
            ]
        ),
        [
            {"processo": "1532139-23.2023.8.26.0228", "ementa": primeira},
            {"processo": "1145600-02.2025.8.26.0053", "ementa": segunda},
        ],
    )

    linhas = texto.split("\n")
    primeira_linha = linhas.index("Processo: 1532139-23.2023.8.26.0228")
    segunda_linha = linhas.index("Processo: 1145600-02.2025.8.26.0053")
    assert linhas[primeira_linha + 1] == f"Ementa: {primeira}"
    assert linhas[segunda_linha + 1] == f"Ementa: {segunda}"
    assert primeira_linha < segunda_linha
    assert "**Classe:**" in linhas[primeira_linha + 2]
    assert linhas[segunda_linha + 2] == "Classe: Apelação Cível"
    assert texto.count("RECURSO IMPROVIDO") == 1
    assert texto.count("Concurso público") == 1


def test_incluir_ementas_keeps_the_summary_with_the_number_and_the_next_steps():
    numero = "1532139-23.2023.8.26.0228"
    texto = incluir_ementas(
        "\n".join(
            [
                f"1. {numero}",
                "Classe: Apelação Criminal",
                "Ementa: Resumo escrito pelo modelo.",
                "",
                "Próximos passos",
                "1. Período",
                "2. Classe",
            ]
        ),
        [{"processo": numero, "ementa": "APELAÇÃO CRIMINAL. Roubo tentado. Condenação mantida."}],
    )

    linhas = texto.split("\n")
    assert linhas[1] == "Ementa: APELAÇÃO CRIMINAL. Roubo tentado. Condenação mantida."
    assert "Resumo escrito pelo modelo." not in texto
    assert linhas[-3:] == ["Próximos passos", "1. Período", "2. Classe"]
    assert texto.count("Ementa:") == 1


def test_incluir_ementas_drops_a_summary_left_after_the_next_steps():
    numero = "1532139-23.2023.8.26.0228"
    oficial = "APELAÇÃO CRIMINAL. Roubo tentado. Condenação mantida."
    texto = incluir_ementas(
        "\n".join(
            [
                f"Processo: {numero}",
                "Classe: Apelação Criminal",
                "",
                "Próximos passos",
                "1. Período",
                "",
                "Ementa: Resumo que não é o texto do tribunal.",
            ]
        ),
        [{"processo": numero, "ementa": oficial}],
    )

    linhas = texto.split("\n")
    assert linhas[1] == f"Ementa: {oficial}"
    assert "Resumo que não é o texto do tribunal." not in texto
    assert "Próximos passos" in linhas
    assert linhas.index("Próximos passos") > linhas.index(f"Ementa: {oficial}")


def test_incluir_ementas_says_the_court_total_instead_of_the_sample():
    numero = "1532139-23.2023.8.26.0228"
    texto = incluir_ementas(
        f"Encontrei 5 decisões para o termo.\n\nProcesso: {numero}\nClasse: Apelação Criminal",
        [{"processo": numero, "ementa": "APELAÇÃO CRIMINAL. Roubo tentado."}],
        total=12108,
        mostradas=5,
    )

    assert "Encontrei 12.108 decisões para o termo." in texto
    assert "Encontrei 5 decisões" not in texto
    assert "As 5 decisões abaixo são uma amostra." in texto
    assert texto.index("12.108") < texto.index("Processo:")


def test_incluir_ementas_keeps_a_total_the_model_already_wrote():
    numero = "1532139-23.2023.8.26.0228"
    texto = incluir_ementas(
        "\n".join(
            [
                "A consulta encontrou 12.108 julgados. As 5 decisões abaixo são uma amostra.",
                f"Processo: {numero}",
            ]
        ),
        [{"processo": numero, "ementa": "APELAÇÃO CRIMINAL. Roubo tentado."}],
        total=12108,
        mostradas=5,
    )

    assert texto.count("12.108") == 1
    assert texto.count("amostra") == 1


def test_incluir_ementas_leaves_a_complete_page_alone():
    numero = "1532139-23.2023.8.26.0228"
    texto = incluir_ementas(
        f"Encontrei 1 decisão.\n\nProcesso: {numero}",
        [{"processo": numero, "ementa": "APELAÇÃO CRIMINAL. Roubo tentado."}],
        total=1,
        mostradas=1,
    )

    assert texto.startswith("Encontrei 1 decisão.")
    assert "amostra" not in texto


def test_incluir_ementas_says_the_search_is_broad_and_suggests_terms():
    primeira = "1532139-23.2023.8.26.0228"
    segunda = "1145600-02.2025.8.26.0053"
    texto = incluir_ementas(
        f"Processo: {primeira}\n\nProcesso: {segunda}",
        [
            {
                "processo": primeira,
                "ementa": "ROUBO majorado. Negativação indevida. Condenação mantida.",
                "classe": "Apelação Cível",
            },
            {
                "processo": segunda,
                "ementa": "ROUBO majorado. Negativação indevida. Absolvição reformada.",
                "classe": "Apelação Cível",
            },
        ],
        total=1649239,
        mostradas=2,
        filtros={"ementa": "roubo"},
        ampla=True,
    )

    abertura = texto.split("\n", 1)[0]
    assert abertura.startswith(
        "A busca é ampla. Encontrei 1.649.239 julgados, então as 2 decisões abaixo são uma amostra."
    )
    assert "Para restringir" in abertura
    assert "majorado" in abertura
    assert "negativação" in abertura
    assert texto.index("A busca é ampla") < texto.index("Processo:")


def test_incluir_ementas_suggests_a_cut_from_the_decisions():
    primeira = "1532139-23.2023.8.26.0228"
    segunda = "1145600-02.2025.8.26.0053"
    texto = incluir_ementas(
        f"Processo: {primeira}\n\nProcesso: {segunda}",
        [
            {
                "processo": primeira,
                "ementa": "ROUBO majorado por arma de fogo. Condenação mantida.",
                "classe": "Apelação Criminal",
                "comarca": "Campinas",
                "data_julgamento": "02/03/2024",
            },
            {
                "processo": segunda,
                "ementa": "ROUBO majorado por arma de fogo. Absolvição reformada.",
                "classe": "Apelação Criminal",
                "comarca": "Campinas",
                "data_julgamento": "11/11/2025",
            },
        ],
        total=80,
        mostradas=2,
        filtros={"ementa": "roubo"},
    )

    assert "o ano de 2025" in texto
    assert "- Classe: Apelação Criminal." in texto
    assert "- Comarca" not in texto
    assert "majorado" in texto
    assert texto.count("Próximos passos") == 1


def test_incluir_ementas_rebuilds_the_answer_when_generation_hits_the_limit():
    from tjsp_cjsg.infra.api.chat import _texto_da_consulta

    numero = "1532139-23.2023.8.26.0228"
    consulta = {
        "total": 12108,
        "decisoes": [
            {
                "processo": numero,
                "ementa": "APELAÇÃO CRIMINAL. Roubo tentado.",
                "classe": "Apelação Criminal",
                "orgao_julgador": "7ª Câmara",
                "data_julgamento": "23/10/2026",
                "comarca": "Orlândia",
                "link": "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=1&cdForo=0&casChecked=true",
            }
        ],
        "filtros": {"ementa": "roubo"},
    }
    texto = incluir_ementas(
        _texto_da_consulta(consulta),
        consulta["decisoes"],
        total=consulta["total"],
        mostradas=1,
        filtros=consulta["filtros"],
    )

    assert "A consulta encontrou 12.108 julgados." in texto
    assert f"Processo: {numero}" in texto
    assert "Ementa: APELAÇÃO CRIMINAL. Roubo tentado." in texto
    assert "cdForo=0" in texto
    assert "- Classe: Apelação Criminal." in texto
    assert "- Comarca" not in texto
    assert "longa demais" not in texto


def test_incluir_ementas_writes_the_next_steps_when_the_model_stops():
    numero = "1532139-23.2023.8.26.0228"
    texto = incluir_ementas(
        f"Processo: {numero}\nClasse: Apelação Criminal",
        [{"processo": numero, "ementa": "APELAÇÃO CRIMINAL. Roubo tentado."}],
    )

    from tjsp_cjsg.infra.api.chat import _FECHAMENTO

    assert texto.endswith(_FECHAMENTO)
    assert texto.count("Próximos passos") == 1


def test_incluir_ementas_keeps_the_official_summary_when_the_model_omits_it():
    numero = "1532139-23.2023.8.26.0228"
    ementa = "APELAÇÃO CRIMINAL. Roubo tentado."
    texto = incluir_ementas(
        "A consulta não citou processo.\n\nPróximos passos\n1. Período",
        [
            {
                "processo": numero,
                "ementa": ementa,
                "link": "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=1",
            }
        ],
    )

    assert f"Ementa: {ementa}" in texto
    assert f"Processo: {numero}" in texto
    assert texto.count("Próximos passos") == 1
    assert texto.index(f"Ementa: {ementa}") < texto.index("Próximos passos")


def test_incluir_ementas_drops_the_copy_written_in_the_paragraph():
    ementa = "APELAÇÃO CRIMINAL. Roubo tentado. Condenação mantida."
    texto = incluir_ementas(
        f"Processo: 1. {ementa}\nEmenta: {ementa}\nEmenta: {ementa}",
        [{"processo": "1", "ementa": ementa}],
    )

    assert texto.count(ementa) == 1
    assert texto.split("\n")[0] == "Processo: 1"


def test_ultimos_filtros_keep_the_class_from_the_tool():
    from tjsp_cjsg.chat import _limpar_filtros, _ultimos_filtros

    payload = json.dumps(
        {
            "filtros": {"classe": "417", "classe_nome": "Apelação Criminal"},
            "decisoes": [{"processo": "1", "ementa": "ROUBO."}],
        }
    )

    filtros = _limpar_filtros(_ultimos_filtros({0: [payload]}, []))

    assert filtros == {"classe": "Apelação Criminal"}


def test_ultimas_decisoes_read_the_tool_result():
    from tjsp_cjsg.chat import _ultimas_decisoes

    payload = json.dumps(
        {
            "content": [
                {
                    "text": json.dumps(
                        {
                            "decisoes": [
                                {"processo": "1", "ementa": "ROUBO em domicílio."},
                            ]
                        }
                    )
                }
            ]
        }
    )

    decisoes = _ultimas_decisoes({0: [payload]}, [])

    assert decisoes[0]["ementa"] == "ROUBO em domicílio."


def test_mensagem_asks_for_terms_from_the_file():
    text = mensagem("", "nexo causal e falha hospitalar")

    assert "termos jurídicos" in text
    assert "nexo causal e falha hospitalar" in text
    assert mensagem("só a pergunta", "") == "só a pergunta"


def test_erro_publico_hides_the_token_limit():
    message = erro_publico(RuntimeError("maximum token limit reached"))

    assert "longa demais" in message
    assert "http" not in message
    assert "longa demais" in erro_publico(RuntimeError("max_output_tokens_exceeded"))


def test_a_cut_tool_payload_still_keeps_the_finished_decisions():
    from tjsp_cjsg.infra.api.chat import _ultima_consulta

    numero = "1532139-23.2023.8.26.0228"
    payload = json.dumps(
        {
            "total": 12108,
            "busca_ampla": True,
            "filtros": {"ementa": "roubo"},
            "decisoes": [
                {
                    "processo": numero,
                    "ementa": "APELAÇÃO CRIMINAL. Roubo tentado.",
                    "classe": "Apelação Criminal",
                },
                {
                    "processo": "0000000-00.2024.8.26.0000",
                    "ementa": "SEGUNDA que será cortada no meio da frase",
                },
            ],
        },
        ensure_ascii=False,
    )
    parcial = payload[: payload.rfind("SEGUNDA") + 3]

    consulta = _ultima_consulta({0: [parcial[:400], parcial[400:]]}, [])

    assert consulta["total"] == 12108
    assert consulta["busca_ampla"] is True
    assert consulta["filtros"]["ementa"] == "roubo"
    assert len(consulta["decisoes"]) == 1
    assert consulta["decisoes"][0]["ementa"] == "APELAÇÃO CRIMINAL. Roubo tentado."


def test_perguntar_writes_from_the_decisions_and_drops_the_model_text(monkeypatch):
    numero = "1000772-24.2025.8.26.0695"
    payload = json.dumps(
        {
            "total": 1676,
            "busca_ampla": True,
            "filtros": {"ementa": "dano moral", "comarca": "0655"},
            "decisoes": [
                {
                    "processo": numero,
                    "ementa": "DANO MORAL. Seguro de vida. Contratação eletrônica.",
                    "classe": "Embargos de Declaração Cível",
                    "comarca": "Nazaré Paulista",
                    "data_julgamento": "24/10/2026",
                    "link": "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=1&cdForo=695&casChecked=true",
                }
            ],
        },
        ensure_ascii=False,
    )

    class Client:
        def invoke_harness(self, **kwargs):
            del kwargs
            return {
                "stream": [
                    {
                        "contentBlockDelta": {
                            "contentBlockIndex": 0,
                            "delta": {"toolResult": [{"text": payload}]},
                        }
                    },
                    {
                        "contentBlockDelta": {
                            "contentBlockIndex": 0,
                            "delta": {
                                "text": (
                                    "Filtrei pela comarca de Nazaré Paulista (0655) "
                                    "e encontrei 1676 decisões."
                                )
                            },
                        }
                    },
                    {"messageStop": {"stopReason": "end_turn"}},
                ]
            }

    monkeypatch.setenv("HARNESS_ARN", "arn:test")
    texto = perguntar("e as de nazare paulista então?", "s" * 33, client=Client())

    assert "Filtrei pela comarca" not in texto
    assert "(0655)" not in texto
    assert f"Processo: {numero}" in texto
    assert "Ementa: DANO MORAL. Seguro de vida. Contratação eletrônica." in texto
    assert "A busca é ampla." in texto
    assert "1.676" in texto
    assert "- Comarca" not in texto
    assert "- Período" in texto
    assert texto.count("Próximos passos") == 1


def test_an_empty_later_page_returns_the_first_page_with_decisions(monkeypatch):
    numero = "1001635-72.2023.8.26.0590"
    vazia = json.dumps(
        {
            "total": 37,
            "busca_ampla": False,
            "filtros": {"ementa": "conta banida plataforma whatsapp", "pagina": 3},
            "decisoes": [],
        }
    )

    class Client:
        def invoke_harness(self, **kwargs):
            del kwargs
            return {
                "stream": [
                    {
                        "contentBlockDelta": {
                            "contentBlockIndex": 0,
                            "delta": {"toolResult": [{"text": vazia}]},
                        }
                    },
                    {
                        "contentBlockDelta": {
                            "contentBlockIndex": 0,
                            "delta": {"text": "A consulta não encontrou julgados com esses filtros nesta página."},
                        }
                    },
                    {"messageStop": {"stopReason": "end_turn"}},
                ]
            }

    def busca(params, **_kwargs):
        assert params.pagina == 1
        assert params.ementa == "conta banida plataforma whatsapp"
        return {
            "total": 37,
            "busca_ampla": False,
            "filtros": {"ementa": params.ementa},
            "decisoes": [
                {
                    "processo": numero,
                    "ementa": "BANIMENTO DE CONTA. WhatsApp.",
                    "classe": "Apelação Cível",
                    "data_julgamento": "11/03/2026",
                    "link": "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=1&cdForo=100&casChecked=true",
                }
            ],
        }

    monkeypatch.setenv("HARNESS_ARN", "arn:test")
    monkeypatch.setattr("tjsp_cjsg.infra.api.chat.search", busca)
    texto = perguntar("whatsapp", "s" * 33, client=Client())

    assert "nesta página" not in texto
    assert f"Processo: {numero}" in texto
    assert "BANIMENTO DE CONTA. WhatsApp." in texto
    assert "37" in texto


def test_a_requested_next_page_keeps_its_decisions(monkeypatch):
    from tjsp_cjsg.infra.api.chat import _primeira_pagina

    called = []
    monkeypatch.setattr("tjsp_cjsg.infra.api.chat.search", lambda *args, **kwargs: called.append(args))
    consulta = {
        "decisoes": [{"processo": "2290737-94.2024.8.26.0000"}],
        "total": 85,
        "mostradas": 1,
        "filtros": {"ementa": "conta banida plataforma", "pagina": 2},
        "busca_ampla": True,
    }

    assert _primeira_pagina("próxima página", consulta) is consulta
    assert called == []


def test_perguntar_keeps_the_model_text_when_no_decision_arrives(monkeypatch):
    class Client:
        def invoke_harness(self, **kwargs):
            del kwargs
            return {
                "stream": [
                    {
                        "contentBlockDelta": {
                            "contentBlockIndex": 0,
                            "delta": {"text": "O tribunal não devolveu julgados."},
                        }
                    },
                    {"messageStop": {"stopReason": "end_turn"}},
                ]
            }

    monkeypatch.setenv("HARNESS_ARN", "arn:test")
    texto = perguntar("dano moral", "s" * 33, client=Client())

    assert texto == "O tribunal não devolveu julgados."


def test_perguntar_builds_the_answer_when_generation_hits_the_limit(monkeypatch):
    numero = "1532139-23.2023.8.26.0228"
    payload = json.dumps(
        {
            "total": 12108,
            "filtros": {"ementa": "roubo"},
            "decisoes": [
                {
                    "processo": numero,
                    "ementa": "APELAÇÃO CRIMINAL. Roubo tentado.",
                    "classe": "Apelação Criminal",
                    "link": "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=1&cdForo=0&casChecked=true",
                }
            ],
        },
        ensure_ascii=False,
    )

    class Client:
        def invoke_harness(self, **kwargs):
            del kwargs
            return {
                "stream": [
                    {
                        "contentBlockDelta": {
                            "contentBlockIndex": 0,
                            "delta": {"toolResult": [{"text": payload[:500]}, {"text": payload[500:]}]},
                        }
                    },
                    {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": "corta no meio"}}},
                    {"messageStop": {"stopReason": "max_tokens"}},
                ]
            }

    monkeypatch.setenv("HARNESS_ARN", "arn:test")
    texto = perguntar("roubo", "s" * 33, client=Client())

    assert "longa demais" not in texto
    assert "corta no meio" not in texto
    assert f"Processo: {numero}" in texto
    assert "Ementa: APELAÇÃO CRIMINAL. Roubo tentado." in texto
    assert "A consulta encontrou 12.108 julgados." in texto


def test_perguntar_keeps_a_full_page_when_the_model_hits_the_token_limit(monkeypatch):
    decisoes = [
        {
            "processo": f"{numero:07d}-00.2024.8.26.0100",
            "classe": "Apelação Criminal",
            "relator": "Ana Lima",
            "orgao_julgador": "1ª Câmara de Direito Criminal",
            "data_julgamento": "02/03/2024",
            "ementa": f"EMBRIAGUEZ AO VOLANTE {numero}. " + "Prova pericial firme e coerente. " * 70,
            "link": f"https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao={numero}&cdForo=0&casChecked=true",
        }
        for numero in range(1, 21)
    ]
    payload = json.dumps(
        {"total": 15906, "busca_ampla": True, "filtros": {"ementa": "embriaguez volante"}, "decisoes": decisoes},
        ensure_ascii=False,
    )
    pedacos = [payload[inicio : inicio + 4000] for inicio in range(0, len(payload), 4000)]

    class Client:
        def invoke_harness(self, **kwargs):
            del kwargs
            return {
                "stream": [
                    *(
                        {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"toolResult": [{"text": pedaco}]}}}
                        for pedaco in pedacos
                    ),
                    {"contentBlockDelta": {"contentBlockIndex": 1, "delta": {"text": "Processo: 0000001 corta"}}},
                    {"messageStop": {"stopReason": "max_tokens"}},
                ]
            }

    monkeypatch.setenv("HARNESS_ARN", "arn:test")
    texto = perguntar("embriaguez volante", "s" * 33, client=Client())

    assert len(payload) > 40000
    assert "corta" not in texto
    assert texto.count("Processo:") == 20
    for numero in range(1, 21):
        assert f"EMBRIAGUEZ AO VOLANTE {numero}." in texto
    assert "A busca é ampla." in texto
    assert "15.906" in texto
    assert texto.count("Próximos passos") == 1


def test_perguntar_recovers_when_the_stream_breaks_the_tool_json(monkeypatch):
    numero = "1532139-23.2023.8.26.0228"
    payload = json.dumps(
        {
            "total": 80,
            "busca_ampla": True,
            "filtros": {"ementa": "roubo"},
            "decisoes": [
                {"processo": numero, "ementa": "APELAÇÃO CRIMINAL. Roubo tentado."},
                {"processo": "0000000-00.2024.8.26.0000", "ementa": "SEGUNDA cortada"},
            ],
        },
        ensure_ascii=False,
    )
    parcial = payload[: payload.rfind("SEGUNDA") + 4]

    class Client:
        def invoke_harness(self, **kwargs):
            del kwargs

            def stream():
                yield {
                    "contentBlockDelta": {
                        "contentBlockIndex": 0,
                        "delta": {"toolResult": [{"text": parcial}]},
                    }
                }
                raise RuntimeError("The maximum token limit was reached")

            return {"stream": stream()}

    monkeypatch.setenv("HARNESS_ARN", "arn:test")
    texto = perguntar("roubo", "s" * 33, client=Client())

    assert "longa demais" not in texto
    assert f"Ementa: APELAÇÃO CRIMINAL. Roubo tentado." in texto
    assert "A busca é ampla." in texto
    assert texto.count("Próximos passos") == 1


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
