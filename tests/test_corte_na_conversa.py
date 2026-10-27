import json

from tjsp_cjsg.billing import conceder_plano
from tjsp_cjsg.store import MemoryStore, set_store

from tests.apoio import criar_conta, pedir


def setup_function():
    set_store(MemoryStore())


def test_the_selected_court_reaches_the_agent_and_stays_on_the_message(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    recebidas = []
    monkeypatch.setattr(
        "tjsp_cjsg.chat.perguntar",
        lambda pergunta, sessao, documento="": recebidas.append(pergunta) or "achei",
    )
    token = criar_conta("cia@example.com")
    conceder_plano(
        "cia@example.com",
        "teste",
        customer_id="cus",
        subscription_id="sub",
        periodo_fim="2099-01-01T00:00:00+00:00",
    )
    created = pedir("POST", "/conversations", cookie=token)
    conversation_id = json.loads(created["body"])["id"]

    response = pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "horas extras", "tribunal": "TRT-15"},
        cookie=token,
    )

    assert response["statusCode"] == 200
    assert recebidas == []
    texto = json.loads(response["body"])["mensagens"][-1]["texto"]
    assert "TRT15" in texto
    assert "horas extras" in texto
    assert "Filtro até aqui" in texto
    mensagem = json.loads(response["body"])["mensagens"][0]
    assert mensagem["texto"] == "horas extras"
    assert mensagem["tribunal"] == "TRT15"


def test_an_unknown_court_is_refused(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    token = criar_conta("dio@example.com")
    conceder_plano(
        "dio@example.com",
        "teste",
        customer_id="cus",
        subscription_id="sub",
        periodo_fim="2099-01-01T00:00:00+00:00",
    )
    created = pedir("POST", "/conversations", cookie=token)
    conversation_id = json.loads(created["body"])["id"]

    response = pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "dano moral", "tribunal": "TJXX"},
        cookie=token,
    )

    assert response["statusCode"] == 400
    assert "TRT15" in json.loads(response["body"])["erro"]


def test_a_court_without_a_reader_has_no_tool(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    recebidas = []
    monkeypatch.setattr(
        "tjsp_cjsg.chat.perguntar",
        lambda pergunta, sessao, documento="": recebidas.append(pergunta) or "sem leitura",
    )
    token = criar_conta("elio@example.com")
    conversation_id = json.loads(pedir("POST", "/conversations", cookie=token)["body"])["id"]

    response = pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "por que essa corte não entra?", "tribunal": "TJRJ"},
        cookie=token,
    )

    assert response["statusCode"] == 200
    assert "Não há ferramenta" in recebidas[0]
    assert "fora da leitura automática" in recebidas[0]


def test_a_court_without_a_reader_explains_the_limit_when_the_year_is_clear(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    chamadas = []
    monkeypatch.setattr(
        "tjsp_cjsg.chat.perguntar",
        lambda pergunta, sessao, documento="": chamadas.append(pergunta) or "nao devia",
    )
    token = criar_conta("ruy@example.com")
    conversation_id = json.loads(pedir("POST", "/conversations", cookie=token)["body"])["id"]

    sent = pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "dano moral em 2024", "tribunal": "TJRJ"},
        cookie=token,
    )

    assert sent["statusCode"] == 200
    assert chamadas == []
    assert "fora da leitura automática" in json.loads(sent["body"])["mensagens"][-1]["texto"]


def test_a_period_is_dropped_on_tjdft_and_kept_as_juntada_on_trt15(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    buscas = []

    def busca(params, **_kwargs):
        buscas.append(params)
        filtros = {"ementa": params.ementa, "tribunal": params.tribunal or "TJSP"}
        if params.inicio:
            filtros["inicio"] = params.inicio
            filtros["fim"] = params.fim
        return {
            "total": 2,
            "busca_ampla": False,
            "filtros": filtros,
            "decisoes": [
                {
                    "processo": "0000001-11.2024.8.07.0001",
                    "classe": "Apelação Cível",
                    "relator": "Bruno",
                    "ementa": "DANO MORAL.",
                    "data_julgamento": "02/03/2024",
                    "link": "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=1&cdForo=0&casChecked=true",
                }
            ],
        }

    monkeypatch.setattr("tjsp_cjsg.infra.api.leitura.search", busca)
    token = criar_conta("nara.corte@example.com")

    def enviar(tribunal: str) -> str:
        conversation_id = json.loads(pedir("POST", "/conversations", cookie=token)["body"])["id"]
        sent = pedir(
            "POST",
            f"/conversations/{conversation_id}/messages",
            {"pergunta": "dano moral em 2024", "tribunal": tribunal},
            cookie=token,
        )
        assert sent["statusCode"] == 200
        return json.loads(sent["body"])["mensagens"][-1]["texto"]

    df = enviar("TJDFT")
    trt = enviar("TRT15")

    assert buscas[0].tribunal == "TJDFT"
    assert buscas[0].inicio == ""
    assert "Nesta corte a leitura não envia o período." in df
    assert "A data é a de juntada." not in df
    assert buscas[1].tribunal == "TRT15"
    assert buscas[1].inicio == "01/01/2024"
    assert "juntada de 01/01/2024 a 31/12/2024" in trt
    assert "A data é a de juntada." in trt

    es = enviar("TJES")
    pa = enviar("TJPA")
    assert buscas[2].tribunal == "TJES"
    assert buscas[2].inicio == "01/01/2024"
    assert "juntada de 01/01/2024 a 31/12/2024" in es
    assert buscas[3].tribunal == "TJPA"
    assert buscas[3].inicio == "01/01/2024"
    assert "julgamento de 01/01/2024 a 31/12/2024" in pa
    assert "não envia o período" not in es
    assert "não envia o período" not in pa


def test_switching_court_confirms_the_filter_and_keeps_dissidio_as_theme(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    buscas = []
    sessoes = []

    def busca(params, **_kwargs):
        buscas.append(params)
        return {
            "total": 1,
            "busca_ampla": False,
            "filtros": {
                "ementa": params.ementa,
                "inicio": params.inicio,
                "fim": params.fim,
                "classe_nome": params.classe,
                "tribunal": params.tribunal or "TJSP",
            },
            "decisoes": [
                {
                    "processo": "1000000-00.2006.8.26.0000",
                    "classe": "Habeas Corpus",
                    "relator": "Ana",
                    "ementa": "HABEAS CORPUS.",
                    "data_julgamento": "26/01/2006",
                    "link": "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=1&cdForo=0&casChecked=true",
                }
            ],
        }

    def responder(pergunta, sessao, documento=""):
        del pergunta, documento
        sessoes.append(sessao)
        return "o modelo não deveria entrar"

    monkeypatch.setattr("tjsp_cjsg.infra.api.leitura.search", busca)
    monkeypatch.setattr("tjsp_cjsg.chat.perguntar", responder)
    token = criar_conta("nara.troca.corte@example.com")
    conversation_id = json.loads(pedir("POST", "/conversations", cookie=token)["body"])["id"]

    def enviar(frase: str, tribunal: str) -> str:
        sent = pedir(
            "POST",
            f"/conversations/{conversation_id}/messages",
            {"pergunta": frase, "tribunal": tribunal},
            cookie=token,
        )
        assert sent["statusCode"] == 200, frase
        return json.loads(sent["body"])["mensagens"][-1]["texto"]

    primeira = enviar("habeas corpus em janeiro de 2006", "TJSP")
    classe = enviar("Apelação Criminal", "TJSP")
    troca = enviar("dissídio", "TRT22")
    pesquisado = enviar("pesquisar", "TRT22")

    assert "Consulta no TJSP" in primeira
    assert "classe Apelação Criminal" in classe
    assert "A consulta passa a ser no TRT22" in troca
    assert "Filtro até aqui: TRT22" in troca
    assert "Tema: dissídio" in troca
    assert "01/01/2006" in troca
    assert "Classe:" not in troca
    assert "valem no TJSP" not in troca
    assert buscas[1].classe == "Apelação Criminal"
    assert pesquisado != "o modelo não deveria entrar"
    assert [item.tribunal for item in buscas] == ["TJSP", "TJSP", "TRT22"]
    assert buscas[2].ementa == "dissídio"
    assert buscas[2].classe == ""
    assert buscas[2].inicio == "01/01/2006"
    assert not sessoes


def test_a_class_outside_tjsp_keeps_the_theme_and_goes_as_a_term(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    buscas = []

    def busca(params, **_kwargs):
        buscas.append(params)
        return {
            "total": 30,
            "busca_ampla": False,
            "filtros": {"ementa": params.ementa, "tribunal": params.tribunal},
            "decisoes": [
                {
                    "processo": "0000793-14.2024.5.09.0133",
                    "classe": "Agravo de Petição",
                    "relator": "Ana",
                    "ementa": f"{params.ementa.upper()}.",
                    "data_julgamento": "26/01/2025",
                    "link": "https://pje.trt9.jus.br/consultaprocessual/detalhe-processo/0000793-14.2024.5.09.0133",
                }
            ],
        }

    monkeypatch.setattr("tjsp_cjsg.infra.api.leitura.search", busca)
    monkeypatch.setattr("tjsp_cjsg.chat.perguntar", lambda *_args, **_kwargs: "o modelo não deveria entrar")
    token = criar_conta("classe.fora.do.tjsp@example.com")
    conversation_id = json.loads(pedir("POST", "/conversations", cookie=token)["body"])["id"]

    def enviar(frase: str, tribunal: str) -> str:
        sent = pedir(
            "POST",
            f"/conversations/{conversation_id}/messages",
            {"pergunta": frase, "tribunal": tribunal},
            cookie=token,
        )
        assert sent["statusCode"] == 200, frase
        return json.loads(sent["body"])["mensagens"][-1]["texto"]

    enviar("teste", "TRT9")
    enviar("pesquisar", "TJAC")
    cartao = enviar("Apelação Cível", "TRT9")
    enviar("pesquisar", "TRT9")
    agravo = enviar("Agravo de Petição", "TRT9")

    assert "Tema: teste" in cartao
    assert "Classe: Apelação Cível" in cartao
    assert "a classe entra como termo" in cartao
    assert [item.ementa for item in buscas] == ["teste", "teste Apelação Cível", "teste Agravo de Petição"]
    assert all(item.classe == "" for item in buscas)
    assert "o modelo não deveria entrar" not in agravo


def test_a_tjsp_class_with_the_word_classe_filters_and_keeps_the_theme(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    buscas = []

    def busca(params, **_kwargs):
        buscas.append(params)
        return {
            "total": 30,
            "busca_ampla": False,
            "filtros": {"ementa": params.ementa, "classe_nome": params.classe, "tribunal": "TJSP"},
            "decisoes": [
                {
                    "processo": "1005003-53.2023.8.26.0020",
                    "classe": params.classe or "Apelação Cível",
                    "relator": "Ana",
                    "ementa": "BANIMENTO DE CONTA.",
                    "data_julgamento": "26/01/2025",
                    "link": "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=1&cdForo=0&casChecked=true",
                }
            ],
        }

    monkeypatch.setattr("tjsp_cjsg.infra.api.leitura.search", busca)
    monkeypatch.setattr("tjsp_cjsg.chat.perguntar", lambda *_args, **_kwargs: "o modelo não deveria entrar")
    token = criar_conta("classe.com.rotulo@example.com")
    conversation_id = json.loads(pedir("POST", "/conversations", cookie=token)["body"])["id"]

    def enviar(frase: str) -> str:
        sent = pedir(
            "POST",
            f"/conversations/{conversation_id}/messages",
            {"pergunta": frase, "tribunal": "TJSP"},
            cookie=token,
        )
        assert sent["statusCode"] == 200, frase
        return json.loads(sent["body"])["mensagens"][-1]["texto"]

    enviar("banimento")
    enviar("pesquisar")
    filtrada = enviar("classe embargos de declaracao civel")

    assert buscas[-1].ementa == "banimento"
    assert buscas[-1].classe == "Embargos de Declaração Cível"
    assert "o modelo não deveria entrar" not in filtrada
