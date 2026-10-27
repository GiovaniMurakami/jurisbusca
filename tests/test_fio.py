import json

from tjsp_cjsg.billing import conceder_plano
from tjsp_cjsg.chat import anotar_filtros
from tjsp_cjsg.store import MemoryStore, set_store

from tests.apoio import criar_conta, pedir


def setup_function():
    set_store(MemoryStore())


def test_a_date_follow_up_keeps_the_previous_class(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    recebidas = []
    buscas = []

    def responder(pergunta, sessao, documento=""):
        recebidas.append(pergunta)
        anotar_filtros({"classe_nome": "Apelação Criminal", "classe": "417"})
        return "achei"

    def busca(params, **_kwargs):
        buscas.append(params)
        return {"total": 0, "busca_ampla": False, "filtros": {"classe_nome": params.classe}, "decisoes": []}

    monkeypatch.setattr("tjsp_cjsg.chat.perguntar", responder)
    monkeypatch.setattr("tjsp_cjsg.infra.api.leitura.search", busca)
    token = criar_conta("eva@example.com")
    conceder_plano(
        "eva@example.com",
        "teste",
        customer_id="cus_teste",
        subscription_id="sub_teste",
        periodo_fim="2099-01-01T00:00:00+00:00",
    )
    conversation_id = json.loads(pedir("POST", "/conversations", cookie=token)["body"])["id"]
    pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "apelação criminal"},
        cookie=token,
    )
    second = pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "da semana passada"},
        cookie=token,
    )

    assert recebidas == []
    assert buscas[0].ementa == ""
    assert buscas[0].classe == "Apelação Criminal"
    assert buscas[0].inicio
    assert buscas[0].fim
    assert buscas[0].inicio != buscas[0].fim
    texto = json.loads(second["body"])["mensagens"][-1]["texto"]
    assert buscas[0].inicio in texto
    assert "divida" not in texto.lower()


def test_dropping_the_date_keeps_the_theme_of_the_thread(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    recebidas = []
    buscas = []

    def responder(pergunta, sessao, documento=""):
        recebidas.append(pergunta)
        anotar_filtros({"ementa": "inocente preso", "inicio": "01/02/2026", "fim": "28/02/2026"})
        return "achei"

    def busca(params, **_kwargs):
        buscas.append(params)
        return {
            "total": 0,
            "busca_ampla": False,
            "filtros": {"ementa": params.ementa, "inicio": params.inicio, "fim": params.fim},
            "decisoes": [],
        }

    monkeypatch.setattr("tjsp_cjsg.chat.perguntar", responder)
    monkeypatch.setattr("tjsp_cjsg.infra.api.leitura.search", busca)
    token = criar_conta("lia@example.com")
    conceder_plano(
        "lia@example.com",
        "teste",
        customer_id="cus_teste",
        subscription_id="sub_teste",
        periodo_fim="2099-01-01T00:00:00+00:00",
    )
    conversation_id = json.loads(pedir("POST", "/conversations", cookie=token)["body"])["id"]
    pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "inocente preso em fevereiro de 2026"},
        cookie=token,
    )
    second = pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "tira esse intervalo"},
        cookie=token,
    )

    assert recebidas == []
    assert buscas[0].ementa == "inocente preso"
    assert buscas[0].inicio == "01/02/2026"
    assert buscas[1].ementa == "inocente preso"
    assert buscas[1].inicio == ""
    assert buscas[1].fim == ""
    assert "sem filtro de data" in json.loads(second["body"])["mensagens"][-1]["texto"]


def test_the_agent_receives_the_whole_thread(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    recebidas = []

    def responder(pergunta, sessao, documento=""):
        recebidas.append(pergunta)
        return (
            'Consulta no TJSP: ementa "inocente preso", página 1.\n\n'
            "Processo: 0000000-00.2026.8.26.0000\n"
            "Ementa: TEXTO LONGO QUE NAO PODE IR"
        )

    monkeypatch.setattr("tjsp_cjsg.chat.perguntar", responder)
    token = criar_conta("nara@example.com")
    conceder_plano(
        "nara@example.com",
        "teste",
        customer_id="cus_teste",
        subscription_id="sub_teste",
        periodo_fim="2099-01-01T00:00:00+00:00",
    )
    conversation_id = json.loads(pedir("POST", "/conversations", cookie=token)["body"])["id"]
    pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "por que o cliente declarado inocente ainda está aprisionado?"},
        cookie=token,
    )
    pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "por que a busca ficou assim?"},
        cookie=token,
    )

    assert len(recebidas) == 2
    assert "declarado inocente" in recebidas[0]
    assert "por que a busca ficou assim?" in recebidas[1]
    assert "TEXTO LONGO QUE NAO PODE IR" not in recebidas[1]


def test_a_later_day_keeps_the_theme_named_earlier_in_the_conversation(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    buscas = []

    def responder(pergunta, sessao, documento=""):
        del pergunta, sessao, documento
        anotar_filtros({"ementa": "primeiro", "inicio": "01/09/2019", "fim": "30/09/2019"})
        return "termo errado"

    def busca(params, **_kwargs):
        buscas.append(params)
        return {
            "total": 2,
            "busca_ampla": False,
            "filtros": {"ementa": params.ementa, "inicio": params.inicio, "fim": params.fim},
            "decisoes": [
                {
                    "processo": "1003300-52.2025.8.26.0009",
                    "classe": "Apelação Cível",
                    "orgao_julgador": "27ª Câmara de Direito Privado",
                    "data_julgamento": "01/09/2019",
                    "ementa": "DANO MORAL. Indenização.",
                    "link": "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=1&cdForo=9",
                }
            ],
        }

    monkeypatch.setattr("tjsp_cjsg.chat.perguntar", responder)
    monkeypatch.setattr("tjsp_cjsg.infra.api.leitura.search", busca)
    token = criar_conta("nara.fio@example.com")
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
        {"pergunta": "primeiro de setembro de 2019"},
        cookie=token,
    )
    sent = pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "pode pesquisar"},
        cookie=token,
    )

    assert buscas[0].ementa == "danos morais"
    assert buscas[0].inicio == "01/09/2019"
    assert buscas[0].fim == "01/09/2019"
    texto = json.loads(sent["body"])["mensagens"][-1]["texto"]
    assert "danos morais" in texto
    assert "DANO MORAL" in texto


def test_a_real_thread_keeps_or_and_not_until_the_next_date(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    buscas = []

    def busca(params, **kwargs):
        buscas.append(params)
        if kwargs.get("teto") == 20:
            return {
                "total": 10,
                "busca_ampla": False,
                "filtros": {"ementa": params.ementa, "inicio": params.inicio, "fim": params.fim},
                "decisoes": [
                    {
                        "processo": "1000000-00.2019.8.26.0100",
                        "classe": "Agravo de Instrumento",
                        "ementa": "DANO MORAL. Agravo.",
                        "link": "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=1&cdForo=100",
                    }
                ],
            }
        return {
            "total": 3,
            "busca_ampla": False,
            "filtros": {
                "ementa": params.ementa,
                "inicio": params.inicio,
                "fim": params.fim,
                "classe_nome": params.classe,
            },
            "decisoes": [
                {
                    "processo": "1003300-52.2025.8.26.0009",
                    "classe": "Agravo de Instrumento",
                    "ementa": "DANO MORAL. Indenização.",
                    "link": "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=1&cdForo=9",
                }
            ],
        }

    monkeypatch.setattr("tjsp_cjsg.chat.perguntar", lambda *_args, **_kwargs: "nao devia chamar o modelo")
    monkeypatch.setattr("tjsp_cjsg.infra.api.leitura.search", busca)
    token = criar_conta("nara.fio.operadores@example.com")
    conversation_id = json.loads(pedir("POST", "/conversations", cookie=token)["body"])["id"]
    frases = [
        "danos morais essa semana",
        "em 2024",
        "dano moral ou dano material",
        "não whatsapp",
        "qualquer classe menos apelação cível",
        "primeiro de setembro de 2019",
    ]
    for frase in frases:
        sent = pedir(
            "POST",
            f"/conversations/{conversation_id}/messages",
            {"pergunta": frase},
            cookie=token,
        )
        assert sent["statusCode"] == 200, frase

    assert [item.ementa for item in buscas] == [
        "danos morais",
        "danos morais",
        "dano moral OU dano material",
        "dano moral OU dano material NÃO whatsapp",
        "dano moral OU dano material NÃO whatsapp",
        "dano moral OU dano material NÃO whatsapp",
    ]
    assert buscas[1].inicio == "01/01/2024"
    assert buscas[1].fim == "31/12/2024"
    assert buscas[3].inicio == "01/01/2024"
    assert buscas[4].classe == ""
    assert buscas[5].inicio == "01/09/2019"
    assert buscas[5].fim == "01/09/2019"
    texto = json.loads(sent["body"])["mensagens"][-1]["texto"]
    assert "dano moral OU dano material NÃO whatsapp" in texto
    assert "01/09/2019" in texto
    assert "deixa de fora a classe Apelação Cível" in texto


def test_a_normal_thread_keeps_the_term_and_leaves_an_open_question_to_the_model(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    chamadas = []
    buscas = []

    def responder(pergunta, sessao, documento=""):
        del sessao, documento
        chamadas.append(pergunta)
        if "embriaguez" in pergunta:
            anotar_filtros({"ementa": "embriaguez"})
        return "segue com o modelo"

    def busca(params, **_kwargs):
        buscas.append(params)
        return {
            "total": 2,
            "busca_ampla": False,
            "filtros": {"ementa": params.ementa, "inicio": params.inicio, "fim": params.fim},
            "decisoes": [
                {
                    "processo": "1501889-63.2022.8.26.0544",
                    "classe": "Apelação Criminal",
                    "ementa": "EMBRIAGUEZ AO VOLANTE.",
                    "link": "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=1&cdForo=544",
                }
            ],
        }

    monkeypatch.setattr("tjsp_cjsg.chat.perguntar", responder)
    monkeypatch.setattr("tjsp_cjsg.infra.api.leitura.search", busca)
    token = criar_conta("nara.fio.normal@example.com")
    conversation_id = json.loads(pedir("POST", "/conversations", cookie=token)["body"])["id"]

    def enviar(frase: str) -> str:
        sent = pedir(
            "POST",
            f"/conversations/{conversation_id}/messages",
            {"pergunta": frase},
            cookie=token,
        )
        assert sent["statusCode"] == 200
        return json.loads(sent["body"])["mensagens"][-1]["texto"]

    assert "Filtro até aqui" in enviar("embriaguez")
    ano = enviar("em 2024")
    pesquisado = enviar("pode pesquisar")
    confirmado = enviar("nao, eu quero o termo embriaguez e a data de filtro é o ano de 2024")
    aberto = enviar("por que a busca deu isso?")

    assert [item.ementa for item in buscas] == ["embriaguez", "embriaguez"]
    assert buscas[0].inicio == "01/01/2024"
    assert buscas[0].fim == "31/12/2024"
    assert "NÃO" not in buscas[1].ementa
    assert "Filtro até aqui" in ano
    assert "01/01/2024" in ano
    assert "EMBRIAGUEZ AO VOLANTE." in pesquisado
    assert "EMBRIAGUEZ AO VOLANTE." in confirmado
    assert aberto == "segue com o modelo"
    assert len(chamadas) == 1


def test_a_thread_names_a_new_theme_and_shortens_the_later_close(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    chamadas = []
    buscas = []

    def responder(pergunta, sessao, documento=""):
        del sessao, documento
        chamadas.append(pergunta)
        return "segue com o modelo"

    def busca(params, **_kwargs):
        buscas.append(params)
        return {
            "total": 12,
            "busca_ampla": False,
            "filtros": {
                "ementa": params.ementa,
                "inicio": params.inicio,
                "fim": params.fim,
                "classe_nome": params.classe,
                "pagina": params.pagina,
            },
            "decisoes": [
                {
                    "processo": "1501889-63.2022.8.26.0544",
                    "classe": "Apelação Cível",
                    "relator": "Ana Lima",
                    "ementa": "DANO MORAL. Indenização por plataforma.",
                    "data_julgamento": "02/03/2024",
                    "link": "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=1&cdForo=544&casChecked=true",
                }
            ],
        }

    monkeypatch.setattr("tjsp_cjsg.chat.perguntar", responder)
    monkeypatch.setattr("tjsp_cjsg.infra.api.leitura.search", busca)
    token = criar_conta("nara.tema@example.com")
    conversation_id = json.loads(pedir("POST", "/conversations", cookie=token)["body"])["id"]

    def enviar(frase: str) -> str:
        sent = pedir(
            "POST",
            f"/conversations/{conversation_id}/messages",
            {"pergunta": frase},
            cookie=token,
        )
        assert sent["statusCode"] == 200, frase
        return json.loads(sent["body"])["mensagens"][-1]["texto"]

    primeira = enviar("embriaguez em 2024")
    assunto = enviar("e o que diz sobre dano moral?")
    plural = enviar("danos morais")
    tambem = enviar("também plataforma")
    classe = enviar("Apelação Criminal")
    aberta = enviar("por que a busca deu isso?")

    assert [item.ementa for item in buscas] == [
        "embriaguez",
        "dano moral",
        "danos morais",
        "danos morais plataforma",
        "danos morais plataforma",
    ]
    assert buscas[0].inicio == "01/01/2024"
    assert buscas[1].inicio == "01/01/2024"
    assert buscas[1].fim == "31/12/2024"
    assert buscas[4].classe == "Apelação Criminal"
    assert "Consulta no TJSP" in primeira
    assert 'ementa "embriaguez"' in primeira
    assert "Relator: Ana Lima" in primeira
    assert "Caso queira explorar mais julgados" in primeira
    assert "Se precisar de outro recorte, é só dizer." in primeira
    assert 'ementa "dano moral"' in assunto
    assert "01/01/2024" in assunto
    assert "Próximos passos" in assunto
    assert "Caso queira explorar mais julgados" not in assunto
    assert "Se precisar de outro recorte" not in assunto
    assert "Singular e plural são consultas diferentes." in plural
    assert 'ementa "danos morais plataforma"' in tambem
    assert "classe Apelação Criminal" in classe
    assert aberta == "segue com o modelo"
    assert "danos morais plataforma" in chamadas[-1]
    assert len(chamadas) == 1


def test_a_date_alone_is_searched_without_a_theme(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    chamadas = []
    buscas = []

    def responder(pergunta, sessao, documento=""):
        del sessao, documento
        chamadas.append(pergunta)
        return "julgados de divida ativa tributaria"

    def busca(params, **_kwargs):
        buscas.append(params)
        return {"total": 0, "busca_ampla": False, "filtros": {"inicio": params.inicio, "fim": params.fim}, "decisoes": []}

    monkeypatch.setattr("tjsp_cjsg.chat.perguntar", responder)
    monkeypatch.setattr("tjsp_cjsg.infra.api.leitura.search", busca)
    token = criar_conta("nara.data@example.com")
    conversation_id = json.loads(pedir("POST", "/conversations", cookie=token)["body"])["id"]
    sent = pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "28 de fevereiro de 2001"},
        cookie=token,
    )

    texto = json.loads(sent["body"])["mensagens"][-1]["texto"]
    assert chamadas == []
    assert buscas[0].ementa == ""
    assert buscas[0].inicio == "28/02/2001"
    assert buscas[0].fim == "28/02/2001"
    assert "divida" not in texto.lower()
    assert "28/02/2001" in texto
    assert "Próximos passos" not in texto
