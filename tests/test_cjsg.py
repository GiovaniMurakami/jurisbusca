from datetime import date
import json
from pathlib import Path

import pytest

from tjsp_cjsg.chat import handler as chat_handler
from tjsp_cjsg.chat import erro_publico, mensagem, parse_body
from tjsp_cjsg.handler import handler
from tjsp_cjsg.parse import parse_page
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


def test_build_response_flags_a_broad_search():
    payload = build_response(SearchParams(livre="erro médico"), FIXTURE)

    assert payload["busca_ampla"] is True
    assert payload["total"] == 12108
    assert "aviso" in payload
    assert len(payload["decisoes"]) == 1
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


def test_search_reads_the_requested_page_after_the_warmup():
    page_one = "https://esaj.tjsp.jus.br/cjsg/trocaDePagina.do?tipoDeDecisao=A&pagina=1"
    page_two = "https://esaj.tjsp.jus.br/cjsg/trocaDePagina.do?tipoDeDecisao=A&pagina=2"
    client = FakeEsaj({page_one: FIXTURE, page_two: "<html>pagina 2</html>"})

    payload = search(
        SearchParams(processo="1015366-43.2020.8.26.0008"),
        client=client,
        today=TODAY,
        sleeper=lambda _seconds: None,
    )

    assert client.gets == [page_two, page_one]
    assert payload["decisoes"][0]["processo"] == "1015366-43.2020.8.26.0008"
    assert any(value == '"erro médico"' for _name, value in client.fields) is False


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


def test_chat_rejects_an_empty_question():
    response = chat_handler({"body": json.dumps({"pergunta": "  "})}, None)

    assert response["statusCode"] == 400
    assert "pergunta" in json.loads(response["body"])["erro"]


def test_chat_keeps_a_long_enough_session(monkeypatch):
    monkeypatch.setattr(
        "tjsp_cjsg.chat.perguntar",
        lambda pergunta, sessao, documento="": f"ok:{pergunta}",
    )
    sessao = "a" * 36

    response = chat_handler(
        {"body": json.dumps({"pergunta": "erro médico", "sessao": sessao})},
        None,
    )

    body = json.loads(response["body"])
    assert response["statusCode"] == 200
    assert body == {"resposta": "ok:erro médico", "sessao": sessao}


def test_chat_accepts_a_document_without_a_question(monkeypatch):
    monkeypatch.setattr(
        "tjsp_cjsg.chat.perguntar",
        lambda pergunta, sessao, documento="": documento[:12],
    )
    sessao = "b" * 36

    response = chat_handler(
        {"body": json.dumps({"documento": "erro médico hospitalar", "sessao": sessao})},
        None,
    )

    assert response["statusCode"] == 200
    assert json.loads(response["body"])["resposta"] == "erro médico "


def test_parse_body_rejects_a_long_document():
    with pytest.raises(ValueError, match="12000"):
        parse_body({"body": json.dumps({"documento": "a" * 12001})})


def test_mensagem_asks_for_terms_from_the_file():
    text = mensagem("", "nexo causal e falha hospitalar")

    assert "termos jurídicos" in text
    assert "nexo causal e falha hospitalar" in text
    assert mensagem("só a pergunta", "") == "só a pergunta"


def test_erro_publico_hides_the_token_limit():
    message = erro_publico(RuntimeError("maximum token limit reached"))

    assert "longa demais" in message
    assert "http" not in message


def test_parse_body_rejects_a_short_session():
    with pytest.raises(ValueError, match="33"):
        parse_body({"body": json.dumps({"pergunta": "tema", "sessao": "curta"})})
