import json

from tjsp_cjsg.chat import anotar_filtros
from tjsp_cjsg.store import MemoryStore, set_store

from tests.apoio import criar_conta, pedir


def setup_function():
    set_store(MemoryStore())


def test_a_named_year_is_searched_without_asking_the_model(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    chamadas = []
    buscas = []

    def responder(pergunta, sessao, documento=""):
        del sessao, documento
        chamadas.append(pergunta)
        anotar_filtros({"ementa": "embriaguez", "inicio": "20/10/2026", "fim": "24/10/2026"})
        return "achei na semana"

    def busca(params, **_kwargs):
        buscas.append(params)
        return {
            "total": 12,
            "busca_ampla": False,
            "filtros": {"ementa": params.ementa, "inicio": params.inicio, "fim": params.fim},
            "decisoes": [
                {
                    "processo": "1500079-71.2025.8.26.0116",
                    "classe": "Apelação Criminal",
                    "orgao_julgador": "4ª Câmara de Direito Criminal",
                    "data_julgamento": "23/10/2024",
                    "ementa": "EMBRIAGUEZ AO VOLANTE.",
                    "link": "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=1&cdForo=116",
                }
            ],
        }

    monkeypatch.setattr("tjsp_cjsg.chat.perguntar", responder)
    monkeypatch.setattr("tjsp_cjsg.infra.api.leitura.search", busca)
    token = criar_conta("nara@example.com")
    conversation_id = json.loads(pedir("POST", "/conversations", cookie=token)["body"])["id"]
    pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "embriaguez"},
        cookie=token,
    )
    sent = pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "nao, eu quero o termo embriaguez e a data de filtro é o ano de 2024"},
        cookie=token,
    )

    assert chamadas == []
    assert buscas[0].ementa == "embriaguez"
    assert buscas[0].inicio == "01/01/2024"
    assert buscas[0].fim == "31/12/2024"
    texto = json.loads(sent["body"])["mensagens"][-1]["texto"]
    assert "01/01/2024" in texto
    assert "31/12/2024" in texto
    assert "20/10/2026" not in texto
    assert "EMBRIAGUEZ AO VOLANTE." in texto
    assert "embriaguez 2024" not in texto


def test_a_class_in_the_sentence_keeps_the_term_and_uses_the_year(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    buscas = []

    def responder(pergunta, sessao, documento=""):
        del pergunta, sessao, documento
        anotar_filtros({"ementa": "embriaguez"})
        return "achei"

    def busca(params, **_kwargs):
        buscas.append(params)
        return {"total": 0, "busca_ampla": False, "filtros": {}, "decisoes": []}

    monkeypatch.setattr("tjsp_cjsg.chat.perguntar", responder)
    monkeypatch.setattr("tjsp_cjsg.infra.api.leitura.search", busca)
    token = criar_conta("lia.classe@example.com")
    conversation_id = json.loads(pedir("POST", "/conversations", cookie=token)["body"])["id"]
    pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "embriaguez"},
        cookie=token,
    )
    sent = pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "apelação criminal em 2024"},
        cookie=token,
    )

    assert buscas[0].ementa == "embriaguez"
    assert buscas[0].classe == "Apelação Criminal"
    assert buscas[0].inicio == "01/01/2024"
    texto = json.loads(sent["body"])["mensagens"][-1]["texto"]
    assert "não encontrou julgados" in texto
    assert "Próximos passos" not in texto


def test_a_class_without_a_previous_term_still_reaches_the_model(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    chamadas = []
    monkeypatch.setattr(
        "tjsp_cjsg.chat.perguntar",
        lambda pergunta, sessao, documento="": chamadas.append(pergunta) or "segue com o modelo",
    )
    token = criar_conta("teo.classe@example.com")
    conversation_id = json.loads(pedir("POST", "/conversations", cookie=token)["body"])["id"]

    sent = pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "apelação criminal em 2024"},
        cookie=token,
    )

    assert chamadas == []
    texto = json.loads(sent["body"])["mensagens"][-1]["texto"]
    assert "Filtro até aqui" in texto
    assert "Apelação Criminal" in texto
    assert "01/01/2024" in texto


def test_any_class_except_civil_appeal_is_left_out_of_the_sample(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    buscas = []

    def responder(pergunta, sessao, documento=""):
        del pergunta, sessao, documento
        anotar_filtros(
            {
                "ementa": "danos morais",
                "classe_nome": "Apelação Cível",
                "inicio": "01/09/2019",
                "fim": "30/09/2019",
            }
        )
        return "achei"

    def busca(params, **kwargs):
        buscas.append(params)
        assert kwargs.get("teto") == 20
        if params.pagina == 1:
            return {
                "total": 25,
                "busca_ampla": True,
                "filtros": {"ementa": params.ementa, "inicio": params.inicio, "fim": params.fim},
                "decisoes": [
                    {
                        "processo": "0066376-58.2012.8.26.0224",
                        "classe": "Apelação Cível",
                        "ementa": "DANOS MORAIS. Apelação.",
                    }
                ],
            }
        return {
            "total": 25,
            "busca_ampla": True,
            "filtros": {"ementa": params.ementa, "inicio": params.inicio, "fim": params.fim},
            "decisoes": [
                {
                    "processo": "1000000-00.2019.8.26.0100",
                    "classe": "Agravo de Instrumento",
                    "ementa": "DANOS MORAIS. Agravo.",
                }
            ],
        }

    monkeypatch.setattr("tjsp_cjsg.chat.perguntar", responder)
    monkeypatch.setattr("tjsp_cjsg.infra.api.leitura.search", busca)
    token = criar_conta("nara.classe@example.com")
    conversation_id = json.loads(pedir("POST", "/conversations", cookie=token)["body"])["id"]
    pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "danos morais"},
        cookie=token,
    )
    pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "em setembro de 2019"},
        cookie=token,
    )
    pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "qualquer classe menos apelacao civel"},
        cookie=token,
    )
    sent = pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "pode pesquisar"},
        cookie=token,
    )

    assert [item.pagina for item in buscas] == [1, 2]
    assert buscas[0].classe == ""
    assert buscas[0].ementa == "danos morais"
    assert buscas[0].inicio == "01/09/2019"
    texto = json.loads(sent["body"])["mensagens"][-1]["texto"]
    assert "deixa de fora a classe Apelação Cível" in texto
    assert "1000000-00.2019.8.26.0100" in texto
    assert "0066376-58.2012.8.26.0224" not in texto


def test_a_saved_page_button_searches_again_without_the_model(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    buscas = []
    chamadas = []

    def busca(params, **_kwargs):
        buscas.append(params)
        return {
            "total": 4,
            "busca_ampla": False,
            "filtros": {
                "ementa": params.ementa,
                "inicio": params.inicio,
                "fim": params.fim,
            },
            "decisoes": [
                {
                    "processo": "0000001-11.2024.8.26.0001",
                    "classe": "Apelação Cível",
                    "relator": "Ana",
                    "ementa": "DANO MORAL.",
                    "data_julgamento": "02/03/2024",
                    "link": "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=1&cdForo=0&casChecked=true",
                }
            ],
        }

    def responder(pergunta, sessao, documento=""):
        del sessao, documento
        chamadas.append(pergunta)
        return "segue com o modelo"

    monkeypatch.setattr("tjsp_cjsg.chat.perguntar", responder)
    monkeypatch.setattr("tjsp_cjsg.infra.api.leitura.search", busca)
    token = criar_conta("nara.recorte@example.com")
    conversation_id = json.loads(pedir("POST", "/conversations", cookie=token)["body"])["id"]
    pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "dano moral em 2024"},
        cookie=token,
    )
    sent = pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "próxima página", "recorte": {"pagina": 2}},
        cookie=token,
    )

    assert sent["statusCode"] == 200
    assert chamadas == []
    assert buscas[1].pagina == 2
    assert buscas[1].ementa == "dano moral"
    assert buscas[1].inicio == "01/01/2024"
