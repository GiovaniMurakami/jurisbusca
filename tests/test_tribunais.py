from datetime import date
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import json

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
    pages = {
        f"{TJAC}/trocaDePagina.do?tipoDeDecisao=A&pagina=1": FIXTURE,
        f"{TJAC}/trocaDePagina.do?tipoDeDecisao=A&pagina=2": "<html></html>",
    }
    client = FakeEsaj(pages)

    payload = search(
        SearchParams(ementa="dano moral", classe="Apelação", tribunal="TJAC"),
        client=client,
        today=TODAY,
        sleeper=lambda _seconds: None,
    )

    assert ("classesTreeSelection.values", "") in client.fields
    assert "classe" not in payload["filtros"]
    assert payload["filtros"]["ementa"] == "dano moral"


def test_unknown_court_names_the_accepted_list():
    with pytest.raises(SearchError, match="TRT15"):
        search(SearchParams(ementa="dano moral", tribunal="TJXX"), today=TODAY)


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
    assert query["texto"] == ['"horas extras"']
    assert "pesquisaSomenteNasEmentas" not in query
    assert "temEmenta" not in query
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


def test_trt2_filters_the_national_search_and_links_its_pje():
    client = FakeTrt(
        200,
        {
            "quantidadeTotal": 1,
            "documentos": [
                {
                    "numeroProcesso": "1000404-15.2025.5.02.0022",
                    "classeProcesso": "Recurso Ordinário Trabalhista",
                    "relator": "Nome do Relator",
                    "turma": "2ª Turma",
                    "ementa": "<p>HORAS EXTRAS. O adicional é devido.</p>",
                    "dataJulgamento": "08/07/2025",
                    "dataJuntada": "09/07/2025",
                }
            ],
        },
    )

    payload = search(
        SearchParams(ementa="horas extras", tribunal="TRT-2", inicio="01/01/2025", fim="31/01/2025"),
        client=client,
        today=TODAY,
        sleeper=lambda _seconds: None,
    )

    query = parse_qs(urlparse(client.urls[0]).query)
    assert query["tribunais"] == ["TRT2"]
    assert payload["filtros"]["tribunal"] == "TRT2"
    assert payload["decisoes"][0]["link"] == (
        "https://pje.trt2.jus.br/consultaprocessual/detalhe-processo/1000404-15.2025.5.02.0022"
    )
    assert "TRT-2" in payload["aviso"]


def test_a_missing_trt_region_is_refused():
    with pytest.raises(SearchError, match="TRT24"):
        search(SearchParams(ementa="dano moral", tribunal="TRT-25"), today=TODAY)


def test_trt15_quotes_only_a_phrase_and_uses_the_acordao_text():
    client = FakeTrt(
        200,
        {
            "quantidadeTotal": 1,
            "documentos": [
                {
                    "numeroProcesso": "0010381-78.2025.5.15.0089",
                    "classeProcesso": "Recurso Ordinário Trabalhista",
                    "relator": "Nome do Relator",
                    "turma": "12ª Câmara",
                    "ementa": " ",
                    "textoAcordao": "<p>" + ("cabeçalho " * 900) + "contrato de trabalho reconhecido.</p>",
                    "dataJulgamento": "10/10/2026",
                    "dataJuntada": "11/10/2026",
                }
            ],
        },
    )

    payload = search_trt(
        SearchParams(ementa="de contrato de trabalho NÃO voluntário", tribunal="TRT15"),
        client=client,
        today=TODAY,
        sleeper=lambda _seconds: None,
    )

    query = parse_qs(urlparse(client.urls[0]).query)
    assert query["texto"] == ["de contrato de trabalho NÃO voluntário"]
    decisao = payload["decisoes"][0]
    assert decisao["ementa_truncada"] is True
    assert decisao["ementa"].startswith("O tribunal não trouxe a ementa.")
    assert "contrato de trabalho" in decisao["ementa"]


def test_trt15_finds_the_phrase_when_the_acordao_has_an_accent():
    client = FakeTrt(
        200,
        {
            "quantidadeTotal": 1,
            "documentos": [
                {
                    "numeroProcesso": "0010816-93.2026.5.15.0064",
                    "classeProcesso": "Recurso Ordinário Trabalhista",
                    "relator": "Nome do Relator",
                    "turma": "3ª Câmara",
                    "ementa": "",
                    "textoAcordao": "<p>" + ("cabeçalho " * 900) + "Dissídio coletivo do setor de saúde.</p>",
                    "dataJulgamento": "02/09/2026",
                    "dataJuntada": "03/09/2026",
                }
            ],
        },
    )

    payload = search_trt(
        SearchParams(ementa="dissidio coletivo", tribunal="TRT15", inicio="01/09/2026", fim="30/09/2026"),
        client=client,
        today=TODAY,
        sleeper=lambda _seconds: None,
    )

    query = parse_qs(urlparse(client.urls[0]).query)
    assert query["texto"] == ['"dissidio coletivo"']
    assert query["dataInicio"] == ["2026-09-01"]
    assert query["dataFim"] == ["2026-09-30"]
    assert "pesquisaSomenteNasEmentas" not in query
    decisao = payload["decisoes"][0]
    assert "Dissídio coletivo" in decisao["ementa"]


def test_trt_keeps_the_official_ementa_and_a_passage_with_the_term():
    client = FakeTrt(
        200,
        {
            "quantidadeTotal": 10000,
            "documentos": [
                {
                    "numeroProcesso": "0100749-56.2024.5.01.0058",
                    "classeProcesso": "Recurso Ordinário Trabalhista",
                    "relator": "Relatora",
                    "turma": "1ª Turma",
                    "ementa": "<p>RECURSO ORDINÁRIO. VÍNCULO DE EMPREGO.</p>",
                    "textoAcordao": "<p>" + ("testemunha " * 900) + "o reclamante fez um teste de três dias.</p>",
                    "dataJulgamento": "10/10/2026",
                    "dataJuntada": "11/10/2026",
                }
            ],
        },
    )

    payload = search_trt(
        SearchParams(ementa="teste", tribunal="TRT1"),
        client=client,
        today=TODAY,
        sleeper=lambda _seconds: None,
    )

    decisao = payload["decisoes"][0]
    assert decisao["ementa"].startswith("RECURSO ORDINÁRIO. VÍNCULO DE EMPREGO.")
    assert "Trecho do acórdão:" in decisao["ementa"]
    assert "teste de três dias" in decisao["ementa"]
    assert payload["total"] == 10000


def test_a_matching_trt_ementa_stays_without_a_passage():
    client = FakeTrt(
        200,
        {
            "quantidadeTotal": 1,
            "documentos": [
                {
                    "numeroProcesso": "0100749-56.2024.5.01.0058",
                    "ementa": "<p>O teste admissional não foi anotado.</p>",
                    "textoAcordao": "<p>texto longo do acórdão sobre outro assunto.</p>",
                }
            ],
        },
    )

    payload = search_trt(
        SearchParams(ementa="teste", tribunal="TRT1"),
        client=client,
        today=TODAY,
        sleeper=lambda _seconds: None,
    )

    assert payload["decisoes"][0]["ementa"] == "O teste admissional não foi anotado."
    assert "Trecho do acórdão" not in payload["decisoes"][0]["ementa"]


def test_a_page_with_a_total_and_no_matching_text_says_the_total():
    from tjsp_cjsg.casos_de_uso.consulta.contexto import _avisos
    from tjsp_cjsg.infra.api.leitura import resposta_lida

    token = _avisos.set(("A data é a de juntada.",))
    try:
        texto = resposta_lida(
            {"total": 10000, "decisoes": [], "busca_ampla": True, "filtros": {}},
            {"ementa": "teste"},
        )
    finally:
        _avisos.reset(token)

    assert "10.000" in texto
    assert "Nenhuma ementa desta página repete os termos da busca." in texto
    assert "não encontrou" not in texto
    assert "A data é a de juntada." in texto


def test_trt15_quotes_each_added_word():
    client = FakeTrt(200, {"quantidadeTotal": 0, "documentos": []})

    search_trt(
        SearchParams(ementa="contrato trabalho dissídio coletivo", tribunal="TRT15"),
        client=client,
        today=TODAY,
        sleeper=lambda _seconds: None,
    )

    query = parse_qs(urlparse(client.urls[0]).query)
    assert query["texto"] == ['"contrato" "trabalho" "dissídio" "coletivo"']


def test_trt15_reports_the_rate_limit():
    client = FakeTrt(429, {"userMessage": "Too Many Requests"})

    with pytest.raises(SearchError, match="limitou"):
        search(
            SearchParams(ementa="horas extras", tribunal="TRT15"),
            client=client,
            today=TODAY,
            sleeper=lambda _seconds: None,
        )


class FakeEstado:
    def __init__(self, status: int, body: bytes) -> None:
        self.status = status
        self.body = body
        self.calls: list[tuple] = []

    def exchange(self, method: str, url: str, body: bytes | None = None, headers=None):
        self.calls.append((method, url, body, headers))
        return self.status, self.body


def test_tjba_opens_the_full_text_from_the_hash():
    client = FakeEstado(
        200,
        b"""{"data":{"filter":{"itemCount":1,"decisoes":[{
            "dataPublicacao":"2025-01-31T03:00:00Z",
            "relator":{"nome":"Relatora"},
            "orgaoJulgador":{"nome":"Quinta Camara Civel"},
            "classe":{"descricao":"Apelacao"},
            "ementa":"Dano moral. A indenizacao foi mantida.",
            "hash":"79fba3af-58db-39d1-b184-64125b513988",
            "numeroProcesso":"0500500-14.2018.8.05.0244"
        }]}}}""",
    )

    payload = search(
        SearchParams(ementa="dano moral", tribunal="TJBA"),
        client=client,
        today=TODAY,
        sleeper=lambda _seconds: None,
    )

    assert client.calls[0][0] == "POST"
    assert client.calls[0][1] == "https://jurisprudenciaws.tjba.jus.br/graphql"
    decisao = payload["decisoes"][0]
    assert decisao["processo"] == "0500500-14.2018.8.05.0244"
    assert decisao["link"] == (
        "https://jurisprudenciaws.tjba.jus.br/inteiroTeor/79fba3af-58db-39d1-b184-64125b513988"
    )
    assert decisao["data_julgamento"] == "31/01/2025"
    assert "indenizacao" in decisao["ementa"]


def test_tjdft_uses_the_acordao_route():
    client = FakeEstado(
        200,
        b"""{"hits":{"value":2},"registros":[{
            "identificador":2191306,
            "uuid":"3c41cfd4-93a2-44f3-a823-90b63d1010ec",
            "processo":"0704828-95.2025.8.07.0019",
            "nomeRelator":"Relator",
            "descricaoOrgaoJulgador":"2a Turma Criminal",
            "dataJulgamento":"2026-10-14T03:00:00.000Z",
            "dataPublicacao":"2026-10-23T18:39:00.000Z",
            "ementa":"Dano moral. A turma manteve a indenizacao."
        }]}""",
    )

    payload = search(
        SearchParams(ementa="dano moral", tribunal="TJDFT"),
        client=client,
        today=TODAY,
        sleeper=lambda _seconds: None,
    )

    assert payload["decisoes"][0]["link"] == (
        "https://jurisdf.tjdft.jus.br/acordaos/2191306/inteiro-teor/3c41cfd4-93a2-44f3-a823-90b63d1010ec"
    )
    assert payload["resultados_por_pagina"] == 20


def test_tjes_filters_the_second_degree_core():
    client = FakeEstado(
        200,
        b"""{"total":1,"docs":[{
            "nr_processo":"0009613-14.2020.8.08.0012",
            "classe_judicial":"APELACAO CIVEL",
            "orgao_julgador":"4a Camara Civel",
            "magistrado":"Relator",
            "dt_juntada":"2026-05-15T21:57:21.391Z",
            "ementa":"Dano moral. O recurso foi desprovido."
        }]}""",
    )

    payload = search(
        SearchParams(ementa="dano moral", tribunal="TJES"),
        client=client,
        today=TODAY,
        sleeper=lambda _seconds: None,
    )

    assert "core=pje2g" in client.calls[0][1]
    assert "juntada" in payload["aviso"]
    assert payload["decisoes"][0]["data_julgamento"] == "15/05/2026"
    assert payload["decisoes"][0]["link"] == "https://sistemas.tjes.jus.br/consulta-jurisprudencia/"


def test_tjes_sends_the_filing_period():
    client = FakeEstado(200, b'{"total":0,"docs":[]}')

    search(
        SearchParams(ementa="dano moral", tribunal="TJES", inicio="01/01/2024", fim="31/12/2024"),
        client=client,
        today=TODAY,
        sleeper=lambda _seconds: None,
    )

    assert "dataIni=2024-01-01" in client.calls[0][1]
    assert "dataFim=2024-12-31" in client.calls[0][1]


def test_tjdft_sends_one_day_and_refuses_a_span():
    with pytest.raises(SearchError, match="intervalo"):
        search(
            SearchParams(ementa="dano moral", tribunal="TJDFT", inicio="01/01/2024", fim="31/12/2024"),
            today=TODAY,
        )

    client = FakeEstado(200, b'{"hits":{"value":0},"registros":[]}')
    search(
        SearchParams(ementa="dano moral", tribunal="TJDFT", inicio="14/10/2026", fim="14/10/2026"),
        client=client,
        today=TODAY,
        sleeper=lambda _seconds: None,
    )

    pedido = json.loads(client.calls[0][2])
    assert pedido["termosAcessorios"] == [{"campo": "dataJulgamento", "valor": "2026-10-14"}]


def test_tjpa_sends_the_judgment_period_and_links_the_document():
    client = FakeEstado(
        200,
        b"""{"data":{"totalElements":1,"content":[{
            "id":36027620,
            "numeroprocesso":"0800462-53.2022.8.14.0044",
            "classe":{"nome":"APELACAO CIVEL"},
            "orgaojulgador":{"nome":"Desembargadora"},
            "orgaojulgadorcolegiado":{"nome":"3a Turma de Direito Publico"},
            "datajulgamento":"2026-04-23",
            "datapublicacao":"2026-05-07",
            "textoementa":"Dano moral. O recurso foi provido."
        }]}}""",
    )
    payload = search(
        SearchParams(ementa="dano moral", tribunal="tjpa", inicio="01/01/2025", fim="31/01/2025"),
        client=client,
        today=TODAY,
        sleeper=lambda _seconds: None,
    )

    pedido = json.loads(client.calls[0][2])
    assert pedido["dataJulgamentoInicio"] == "2025-01-01"
    assert pedido["dataJulgamentoFim"] == "2025-01-31"
    assert "julgamento" in payload["aviso"]
    assert payload["decisoes"][0]["link"] == "https://jurisprudencia.tjpa.jus.br/documento/36027620"
    assert payload["decisoes"][0]["orgao_julgador"] == "3a Turma de Direito Publico"
    assert payload["filtros"]["tribunal"] == "TJPA"


def test_tjsc_reads_the_public_process_link():
    html = """
        <a href="https://eproc1g.tjsc.jus.br/eproc/externo_controlador.php?acao=processo_seleciona_publica&num_processo=50389619220268240090" class="numero-processo">
            5038961-92.2026.8.24.0090/SC
        </a>
        <span>RCIJEF - RECURSO CIVEL</span>
        <div class="resLabel">ORGAO JULGADOR</div><div class="resValue">2a Turma Recursal</div>
        <div class="resLabel">DATA DO JULGAMENTO</div><div class="resValue">23/01/2026</div>
        <div class="resLabel">RELATOR</div><div class="resValue">Relator</div>
        <div class="resLabel">EMENTA</div><div class="resValue">Dano moral. O recurso foi conhecido.</div>
        12 registros encontrados
    """.encode()
    client = FakeEstado(200, html)

    payload = search(
        SearchParams(ementa="dano moral", tribunal="TJSC"),
        client=client,
        today=TODAY,
        sleeper=lambda _seconds: None,
    )

    decisao = payload["decisoes"][0]
    assert decisao["processo"] == "5038961-92.2026.8.24.0090"
    assert decisao["classe"] == "RECURSO CIVEL"
    assert decisao["orgao_julgador"] == "2a Turma Recursal"
    assert "num_processo=50389619220268240090" in decisao["link"]
    assert payload["total"] == 12
    assert payload["resultados_por_pagina"] == 10


def test_captcha_court_stops_before_the_request(capsys):
    with pytest.raises(SearchError, match="verificação"):
        search(SearchParams(ementa="dano moral", tribunal="TJAP"), today=TODAY)

    saida = capsys.readouterr().out
    assert '"tribunal": "TJAP"' in saida
    assert '"tipo": "verificacao"' in saida


def test_the_first_state_page_does_not_wait():
    pausas: list[int] = []
    client = FakeEstado(200, b'{"data":{"filter":{"itemCount":0,"decisoes":[]}}}')
    search(
        SearchParams(ementa="dano moral", tribunal="TJBA"),
        client=client,
        today=TODAY,
        sleeper=pausas.append,
    )
    assert pausas == []
    search(
        SearchParams(ementa="dano moral", tribunal="TJBA", pagina=2),
        client=client,
        today=TODAY,
        sleeper=pausas.append,
    )
    assert pausas == [1]


def test_a_court_without_a_reader_explains_the_limit():
    with pytest.raises(SearchError, match="TJRJ"):
        search(SearchParams(ementa="dano moral", tribunal="TJRJ"), today=TODAY)
