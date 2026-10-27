import json

from tjsp_cjsg.accounts import cookie_header
from tjsp_cjsg.billing import conceder_plano
from tjsp_cjsg.chat import anotar_filtros, handler
from tjsp_cjsg.store import MemoryStore, set_store


def setup_function():
    set_store(MemoryStore())


def test_login_sets_an_httponly_cookie(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "true")
    created = _request("POST", "/signup", {"email": "ana@example.com", "password": "senha-forte", "aceite": True})

    assert created["statusCode"] == 201
    assert created.get("cookies") in (None, [])
    assert json.loads(created["body"])["confirmacao"] == "enviada"
    bloqueado = _request("POST", "/login", {"email": "ana@example.com", "password": "senha-forte"})
    assert bloqueado["statusCode"] == 403

    confirmado = _request("POST", "/confirmar", {"token": _token_do_email()})
    cookie = confirmado["cookies"][0]
    assert cookie.startswith("tjsp_sessao=")
    assert "HttpOnly" in cookie
    assert "Secure" in cookie
    assert "SameSite=Lax" in cookie
    assert "tjsp_sessao=" + _token(cookie) not in confirmado["body"]

    me = _request("GET", "/me", cookie=_token(cookie))
    assert me["statusCode"] == 200
    assert json.loads(me["body"])["email"] == "ana@example.com"


def test_a_conversation_keeps_the_same_harness_session(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    sessions = []
    monkeypatch.setattr(
        "tjsp_cjsg.chat.perguntar",
        lambda pergunta, sessao, documento="": sessions.append(sessao) or f"achei {pergunta}",
    )
    token = _conta("bia@example.com")
    conceder_plano(
        "bia@example.com",
        "teste",
        customer_id="cus_teste",
        subscription_id="sub_teste",
        periodo_fim="2099-01-01T00:00:00+00:00",
    )
    created = _request("POST", "/conversations", cookie=token)
    conversation_id = json.loads(created["body"])["id"]

    first = _request(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "por que a primeira busca ficou assim?"},
        cookie=token,
    )
    second = _request(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "por que a busca deu isso?"},
        cookie=token,
    )

    assert first["statusCode"] == 200
    assert sessions[0] == sessions[1]
    body = json.loads(second["body"])
    assert [item["papel"] for item in body["mensagens"]] == ["user", "assistant", "user", "assistant"]
    assert body["titulo"] == "por que a primeira busca ficou assim?"


def test_a_token_limit_without_decisions_is_retried_on_a_new_session(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    calls = []

    def responder(pergunta, sessao, documento=""):
        del pergunta, documento
        calls.append(sessao)
        if len(calls) == 1:
            raise RuntimeError("maximum token")
        return "A consulta encontrou 10 julgados."

    monkeypatch.setattr("tjsp_cjsg.chat.perguntar", responder)
    token = _conta("lia@example.com")
    conceder_plano(
        "lia@example.com",
        "teste",
        customer_id="cus_teste",
        subscription_id="sub_teste",
        periodo_fim="2099-01-01T00:00:00+00:00",
    )
    conversation_id = json.loads(_request("POST", "/conversations", cookie=token)["body"])["id"]

    sent = _request(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "por que a busca deu isso?"},
        cookie=token,
    )

    assert sent["statusCode"] == 200
    assert calls[0] != calls[1]
    body = json.loads(sent["body"])
    assert "longa demais" not in json.dumps(body)
    assert "10 julgados" in body["mensagens"][-1]["texto"]


def test_a_second_token_failure_stays_out_of_the_history(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    calls = []

    def responder(pergunta, sessao, documento=""):
        del pergunta, documento
        calls.append(sessao)
        if len(calls) < 3:
            raise RuntimeError("maximum token")
        return "A consulta encontrou 4 julgados."

    monkeypatch.setattr("tjsp_cjsg.chat.perguntar", responder)
    token = _conta("rui@example.com")
    conceder_plano(
        "rui@example.com",
        "teste",
        customer_id="cus_teste",
        subscription_id="sub_teste",
        periodo_fim="2099-01-01T00:00:00+00:00",
    )
    conversation_id = json.loads(_request("POST", "/conversations", cookie=token)["body"])["id"]

    failed = _request(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "por que a busca deu isso?"},
        cookie=token,
    )
    sent = _request(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "por que de novo?"},
        cookie=token,
    )

    assert failed["statusCode"] == 502
    assert "longa demais" in failed["body"]
    assert sent["statusCode"] == 200
    assert calls[0] != calls[1]
    assert calls[2] not in calls[:2]
    mensagens = json.loads(sent["body"])["mensagens"]
    assert [item["papel"] for item in mensagens] == ["user", "assistant"]
    assert "4 julgados" in mensagens[-1]["texto"]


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
    monkeypatch.setattr("tjsp_cjsg.infra.api.chat.search", busca)
    token = _conta("eva@example.com")
    conceder_plano(
        "eva@example.com",
        "teste",
        customer_id="cus_teste",
        subscription_id="sub_teste",
        periodo_fim="2099-01-01T00:00:00+00:00",
    )
    conversation_id = json.loads(_request("POST", "/conversations", cookie=token)["body"])["id"]
    _request(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "apelação criminal"},
        cookie=token,
    )
    second = _request(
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
    monkeypatch.setattr("tjsp_cjsg.infra.api.chat.search", busca)
    token = _conta("lia@example.com")
    conceder_plano(
        "lia@example.com",
        "teste",
        customer_id="cus_teste",
        subscription_id="sub_teste",
        periodo_fim="2099-01-01T00:00:00+00:00",
    )
    conversation_id = json.loads(_request("POST", "/conversations", cookie=token)["body"])["id"]
    _request(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "inocente preso em fevereiro de 2026"},
        cookie=token,
    )
    second = _request(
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
    token = _conta("nara@example.com")
    conceder_plano(
        "nara@example.com",
        "teste",
        customer_id="cus_teste",
        subscription_id="sub_teste",
        periodo_fim="2099-01-01T00:00:00+00:00",
    )
    conversation_id = json.loads(_request("POST", "/conversations", cookie=token)["body"])["id"]
    _request(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "por que o cliente declarado inocente ainda está aprisionado?"},
        cookie=token,
    )
    _request(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "por que a busca ficou assim?"},
        cookie=token,
    )

    assert len(recebidas) == 2
    assert "declarado inocente" in recebidas[0]
    assert "por que a busca ficou assim?" in recebidas[1]
    assert "TEXTO LONGO QUE NAO PODE IR" not in recebidas[1]


def test_the_selected_court_reaches_the_agent_and_stays_on_the_message(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    recebidas = []
    monkeypatch.setattr(
        "tjsp_cjsg.chat.perguntar",
        lambda pergunta, sessao, documento="": recebidas.append(pergunta) or "achei",
    )
    token = _conta("cia@example.com")
    conceder_plano(
        "cia@example.com",
        "teste",
        customer_id="cus",
        subscription_id="sub",
        periodo_fim="2099-01-01T00:00:00+00:00",
    )
    created = _request("POST", "/conversations", cookie=token)
    conversation_id = json.loads(created["body"])["id"]

    response = _request(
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
    token = _conta("dio@example.com")
    conceder_plano(
        "dio@example.com",
        "teste",
        customer_id="cus",
        subscription_id="sub",
        periodo_fim="2099-01-01T00:00:00+00:00",
    )
    created = _request("POST", "/conversations", cookie=token)
    conversation_id = json.loads(created["body"])["id"]

    response = _request(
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
    token = _conta("elio@example.com")
    conversation_id = json.loads(_request("POST", "/conversations", cookie=token)["body"])["id"]

    response = _request(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "por que essa corte não entra?", "tribunal": "TJRJ"},
        cookie=token,
    )

    assert response["statusCode"] == 200
    assert "Não há ferramenta" in recebidas[0]
    assert "fora da leitura automática" in recebidas[0]


def test_me_without_a_cookie_asks_for_login():
    response = _request("GET", "/me")

    assert response["statusCode"] == 401
    assert "Entre" in json.loads(response["body"])["erro"]


def test_archive_hides_the_conversation_until_it_is_restored(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    token = _conta("lia@example.com")
    conversation_id = json.loads(_request("POST", "/conversations", cookie=token)["body"])["id"]

    archived = _request("POST", f"/conversations/{conversation_id}/arquivo", {"arquivada": True}, cookie=token)
    listed = _request("GET", "/conversations", cookie=token)
    stored = _request("GET", "/conversations/arquivadas", cookie=token)

    assert archived["statusCode"] == 200
    assert json.loads(archived["body"])["arquivada"] is True
    assert json.loads(listed["body"])["conversas"] == []
    assert json.loads(stored["body"])["conversas"][0]["id"] == conversation_id

    restored = _request("POST", f"/conversations/{conversation_id}/arquivo", {"arquivada": False}, cookie=token)
    back = _request("GET", "/conversations", cookie=token)

    assert json.loads(restored["body"])["arquivada"] is False
    assert json.loads(back["body"])["conversas"][0]["id"] == conversation_id


def test_a_share_link_reads_the_thread_without_a_session(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    monkeypatch.setattr("tjsp_cjsg.chat.perguntar", lambda pergunta, sessao, documento="": "achei o julgado")
    token = _conta("nara@example.com")
    conversation_id = json.loads(_request("POST", "/conversations", cookie=token)["body"])["id"]
    _request(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "por que a busca deu isso?"},
        cookie=token,
    )

    shared = _request("POST", f"/conversations/{conversation_id}/compartilhar", cookie=token)
    again = _request("POST", f"/conversations/{conversation_id}/compartilhar", cookie=token)
    link = json.loads(shared["body"])["token"]
    public = _request("GET", f"/compartilhamentos/{link}")

    assert shared["statusCode"] == 200
    assert json.loads(again["body"])["token"] == link
    body = json.loads(public["body"])
    assert public["statusCode"] == 200
    assert body["titulo"] == "por que a busca deu isso?"
    assert body["mensagens"][1]["texto"] == "achei o julgado"
    assert "email" not in body

    _request("DELETE", f"/conversations/{conversation_id}", cookie=token)
    missing = _request("GET", f"/compartilhamentos/{link}")
    assert missing["statusCode"] == 404


def _conta(email: str) -> str:
    criado = _request("POST", "/signup", {"email": email, "password": "senha-forte", "aceite": True})
    assert criado["statusCode"] == 201
    token = _token(_request("POST", "/confirmar", {"token": _token_do_email()})["cookies"][0])
    conceder_plano(
        email,
        "teste",
        customer_id="cus",
        subscription_id="sub",
        periodo_fim="2099-01-01T00:00:00+00:00",
    )
    return token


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
    monkeypatch.setattr("tjsp_cjsg.infra.api.chat.search", busca)
    token = _conta("nara.fio@example.com")
    conversation_id = json.loads(_request("POST", "/conversations", cookie=token)["body"])["id"]
    _request(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "danos morais"},
        cookie=token,
    )
    _request(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "primeiro de setembro de 2019"},
        cookie=token,
    )
    sent = _request(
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
    monkeypatch.setattr("tjsp_cjsg.infra.api.chat.search", busca)
    token = _conta("nara@example.com")
    conversation_id = json.loads(_request("POST", "/conversations", cookie=token)["body"])["id"]
    _request(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "embriaguez"},
        cookie=token,
    )
    sent = _request(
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
    monkeypatch.setattr("tjsp_cjsg.infra.api.chat.search", busca)
    token = _conta("lia.classe@example.com")
    conversation_id = json.loads(_request("POST", "/conversations", cookie=token)["body"])["id"]
    _request(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "embriaguez"},
        cookie=token,
    )
    sent = _request(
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
    token = _conta("teo.classe@example.com")
    conversation_id = json.loads(_request("POST", "/conversations", cookie=token)["body"])["id"]

    sent = _request(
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


def test_a_court_without_a_reader_explains_the_limit_when_the_year_is_clear(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    chamadas = []
    monkeypatch.setattr(
        "tjsp_cjsg.chat.perguntar",
        lambda pergunta, sessao, documento="": chamadas.append(pergunta) or "nao devia",
    )
    token = _conta("ruy@example.com")
    conversation_id = json.loads(_request("POST", "/conversations", cookie=token)["body"])["id"]

    sent = _request(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "dano moral em 2024", "tribunal": "TJRJ"},
        cookie=token,
    )

    assert sent["statusCode"] == 200
    assert chamadas == []
    assert "fora da leitura automática" in json.loads(sent["body"])["mensagens"][-1]["texto"]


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
    monkeypatch.setattr("tjsp_cjsg.infra.api.chat.search", busca)
    token = _conta("nara.classe@example.com")
    conversation_id = json.loads(_request("POST", "/conversations", cookie=token)["body"])["id"]
    _request(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "danos morais"},
        cookie=token,
    )
    _request(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "em setembro de 2019"},
        cookie=token,
    )
    _request(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "qualquer classe menos apelacao civel"},
        cookie=token,
    )
    sent = _request(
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
    monkeypatch.setattr("tjsp_cjsg.infra.api.chat.search", busca)
    token = _conta("nara.fio.operadores@example.com")
    conversation_id = json.loads(_request("POST", "/conversations", cookie=token)["body"])["id"]
    frases = [
        "danos morais essa semana",
        "em 2024",
        "dano moral ou dano material",
        "não whatsapp",
        "qualquer classe menos apelação cível",
        "primeiro de setembro de 2019",
    ]
    for frase in frases:
        sent = _request(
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
    monkeypatch.setattr("tjsp_cjsg.infra.api.chat.search", busca)
    token = _conta("nara.fio.normal@example.com")
    conversation_id = json.loads(_request("POST", "/conversations", cookie=token)["body"])["id"]

    def enviar(frase: str) -> str:
        sent = _request(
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
    monkeypatch.setattr("tjsp_cjsg.infra.api.chat.search", busca)
    token = _conta("nara.tema@example.com")
    conversation_id = json.loads(_request("POST", "/conversations", cookie=token)["body"])["id"]

    def enviar(frase: str) -> str:
        sent = _request(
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

    monkeypatch.setattr("tjsp_cjsg.infra.api.chat.search", busca)
    token = _conta("nara.corte@example.com")

    def enviar(tribunal: str) -> str:
        conversation_id = json.loads(_request("POST", "/conversations", cookie=token)["body"])["id"]
        sent = _request(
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

    monkeypatch.setattr("tjsp_cjsg.infra.api.chat.search", busca)
    monkeypatch.setattr("tjsp_cjsg.chat.perguntar", responder)
    token = _conta("nara.troca.corte@example.com")
    conversation_id = json.loads(_request("POST", "/conversations", cookie=token)["body"])["id"]

    def enviar(frase: str, tribunal: str) -> str:
        sent = _request(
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
    monkeypatch.setattr("tjsp_cjsg.infra.api.chat.search", busca)
    token = _conta("nara.recorte@example.com")
    conversation_id = json.loads(_request("POST", "/conversations", cookie=token)["body"])["id"]
    _request(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "dano moral em 2024"},
        cookie=token,
    )
    sent = _request(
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
    monkeypatch.setattr("tjsp_cjsg.infra.api.chat.search", busca)
    token = _conta("nara.data@example.com")
    conversation_id = json.loads(_request("POST", "/conversations", cookie=token)["body"])["id"]
    sent = _request(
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


def test_cookie_header_is_httponly():
    header = cookie_header("segredo", secure=True)

    assert "HttpOnly" in header
    assert "Secure" in header
    assert header.startswith("tjsp_sessao=segredo;")


def test_signup_stays_closed_when_registration_is_shut(monkeypatch):
    monkeypatch.setenv("CADASTRO_ABERTO", "false")

    response = _request(
        "POST",
        "/signup",
        {"email": "nova@example.com", "password": "senha-forte", "aceite": True},
    )

    assert response["statusCode"] == 403
    assert json.loads(response["body"])["erro"] == "O cadastro está fechado no momento."


def test_signup_without_acceptance_is_refused():
    recusado = _request("POST", "/signup", {"email": "sem@example.com", "password": "senha-forte"})
    termos = _request("GET", "/termos")

    assert recusado["statusCode"] == 400
    assert "termos" in json.loads(recusado["body"])["erro"]
    publicado = json.loads(termos["body"])
    assert publicado["versao"] == "2026-10-25"
    assert "@" in publicado["contato"]


def test_an_existing_account_accepts_before_the_next_message():
    from tjsp_cjsg.store import get_store

    token = _conta("velha@example.com")
    conceder_plano(
        "velha@example.com",
        "teste",
        customer_id="cus",
        subscription_id="sub",
        periodo_fim="2099-01-01T00:00:00+00:00",
    )
    conversation_id = json.loads(_request("POST", "/conversations", cookie=token)["body"])["id"]
    perfil = get_store().get("USER#velha@example.com", "PROFILE")
    perfil.pop("termosVersao")
    perfil.pop("termosAceitosEm")
    get_store().put(perfil)

    bloqueada = _request("POST", "/conversations", cookie=token)
    mensagem = _request(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "dano moral"},
        cookie=token,
    )
    legado = _request("POST", "/", {"pergunta": "dano moral"}, cookie=token)
    checkout = _request(
        "POST",
        "/assinatura/checkout",
        {"plano": "teste", "retorno": "https://main.d34vbamn1fgnay.amplifyapp.com"},
        cookie=token,
    )
    sem_aceite = _request("POST", "/conta/termos", {"aceite": False}, cookie=token)
    aceite = _request("POST", "/conta/termos", {"aceite": True}, cookie=token)
    criada = _request("POST", "/conversations", cookie=token)

    assert bloqueada["statusCode"] == 403
    assert mensagem["statusCode"] == 403
    assert legado["statusCode"] == 403
    assert checkout["statusCode"] == 403
    assert sem_aceite["statusCode"] == 400
    assert aceite["statusCode"] == 204
    assert criada["statusCode"] == 201
    assert json.loads(_request("GET", "/me", cookie=token)["body"])["termos"]["aceito"] is True


def test_deleting_the_account_removes_the_thread_the_link_and_the_stripe_customer():
    from tjsp_cjsg.billing import set_pagamento
    from tjsp_cjsg.store import get_store

    class _Pagamento:
        def __init__(self) -> None:
            self.cliente = ""
            self.falha = False

        def encerrar(self, customer_id: str) -> None:
            if self.falha:
                raise ValueError("Não foi possível falar com o Stripe.")
            self.cliente = customer_id

    pagamento = _Pagamento()
    set_pagamento(pagamento)
    try:
        token = _conta("apaga@example.com")
        outro = _token(
            _request("POST", "/login", {"email": "apaga@example.com", "password": "senha-forte"})["cookies"][0]
        )
        conversation_id = json.loads(_request("POST", "/conversations", cookie=token)["body"])["id"]
        link = json.loads(
            _request("POST", f"/conversations/{conversation_id}/compartilhar", cookie=token)["body"]
        )["token"]
        errada = _request("DELETE", "/conta", {"password": "senha-errada"}, cookie=token)
        pagamento.falha = True
        falha = _request("DELETE", "/conta", {"password": "senha-forte"}, cookie=token)
        ainda = _request("GET", "/me", cookie=token)
        pagamento.falha = False
        apagada = _request("DELETE", "/conta", {"password": "senha-forte"}, cookie=token)

        assert errada["statusCode"] == 401
        assert falha["statusCode"] == 502
        assert "continua" in json.loads(falha["body"])["erro"]
        assert ainda["statusCode"] == 200
        assert _request("GET", "/me", cookie=token)["statusCode"] == 401
        assert _request("GET", "/me", cookie=outro)["statusCode"] == 401
        assert _request("GET", f"/compartilhamentos/{link}")["statusCode"] == 404
        assert apagada["statusCode"] == 204
        assert pagamento.cliente == "cus"
        assert get_store().get("USER#apaga@example.com", "PROFILE") is None
    finally:
        set_pagamento(None)


def test_homolog_publishes_its_own_mcp_address(monkeypatch):
    from tjsp_cjsg.casos_de_uso.conta.conexao import _url_publica

    monkeypatch.delenv("MCP_URL", raising=False)
    monkeypatch.setenv("SITE_URL", "https://homolog.jurisbusca.com.br")

    assert _url_publica() == "https://homologapi.jurisbusca.com.br/mcp"

    monkeypatch.setenv("MCP_URL", "https://api.jurisbusca.com.br/mcp")
    monkeypatch.setenv("SITE_URL", "https://homolog.jurisbusca.com.br")

    assert _url_publica() == "https://api.jurisbusca.com.br/mcp"


def test_a_remote_mcp_searches_with_the_login_access(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    monkeypatch.setenv("MCP_URL", "https://api.jurisbusca.com.br/mcp")
    vistas = []

    def responder(pergunta, sessao, documento=""):
        vistas.append((pergunta, sessao, documento))
        return "Consulta no TRT2."

    monkeypatch.setattr("tjsp_cjsg.chat.perguntar", responder)
    from tjsp_cjsg.billing import set_pagamento

    class _Pagamento:
        def encerrar(self, customer_id: str) -> None:
            del customer_id

    set_pagamento(_Pagamento())
    try:
        token = _conta("ia@example.com")
        corpo = {"token": _acesso_pelo_login("ia@example.com")}
        sessao = "12345678-1234-1234-1234-123456789abc"

        assert _request("POST", "/conta/conexao", cookie=token)["statusCode"] == 404

        sem_token = handler(
            {
                "requestContext": {"http": {"method": "POST", "path": "/mcp"}},
                "headers": {"origin": "https://claude.ai"},
                "body": json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}),
            },
            None,
        )
        assert sem_token["statusCode"] == 401

        pedido = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": "consultar_jurisprudencia",
                "arguments": {"pergunta": "horas extras em 2024", "tribunal": "TRT2"},
            },
        }
        chamada = handler(
            {
                "requestContext": {"http": {"method": "POST", "path": "/mcp"}},
                "headers": {"authorization": f"Bearer {corpo['token']}", "mcp-session-id": sessao},
                "body": json.dumps(pedido),
            },
            None,
        )
        saida = json.loads(chamada["body"])

        assert chamada["statusCode"] == 200
        assert saida["result"]["isError"] is False
        assert "TRT2" in saida["result"]["content"][0]["text"]
        assert vistas[0][1] == sessao
        assert "buscar_trt2" in vistas[0][0]

        assert _request("DELETE", "/conta", {"password": "senha-forte"}, cookie=token)["statusCode"] == 204
        revogada = handler(
            {
                "requestContext": {"http": {"method": "POST", "path": "/mcp"}},
                "headers": {"authorization": f"Bearer {corpo['token']}"},
                "body": json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/list"}),
            },
            None,
        )
        assert revogada["statusCode"] == 401
    finally:
        set_pagamento(None)


def _acesso_pelo_login(email: str) -> str:
    """O access token que a IA recebe depois do login por OAuth."""
    import base64
    import hashlib
    from urllib.parse import parse_qs, urlencode, urlparse

    volta = "http://localhost:8787/callback"
    verificador = "v" * 48
    desafio = base64.urlsafe_b64encode(hashlib.sha256(verificador.encode()).digest()).rstrip(b"=").decode()

    def chamar(caminho: str, corpo: str, tipo: str) -> dict:
        return handler(
            {
                "requestContext": {"http": {"method": "POST", "path": caminho}},
                "headers": {"content-type": tipo},
                "body": corpo,
            },
            None,
        )

    registro = json.loads(
        chamar("/oauth/register", json.dumps({"client_name": "Cursor", "redirect_uris": [volta]}), "application/json")["body"]
    )
    autorizacao = chamar(
        "/oauth/authorize",
        urlencode(
            {
                "response_type": "code",
                "client_id": registro["client_id"],
                "redirect_uri": volta,
                "code_challenge": desafio,
                "code_challenge_method": "S256",
                "email": email,
                "password": "senha-forte",
            }
        ),
        "application/x-www-form-urlencoded",
    )
    codigo = parse_qs(urlparse(autorizacao["headers"]["location"]).query)["code"][0]
    troca = chamar(
        "/oauth/token",
        urlencode(
            {
                "grant_type": "authorization_code",
                "code": codigo,
                "redirect_uri": volta,
                "client_id": registro["client_id"],
                "code_verifier": verificador,
            }
        ),
        "application/x-www-form-urlencoded",
    )
    return json.loads(troca["body"])["access_token"]


def _request(method: str, path: str, body: dict | None = None, cookie: str = "") -> dict:
    event = {
        "requestContext": {"http": {"method": method, "path": path}},
        "headers": {"cookie": f"tjsp_sessao={cookie}"} if cookie else {},
        "body": "" if body is None else json.dumps(body),
    }
    return handler(event, None)


def _token(cookie: str) -> str:
    return cookie.split(";", 1)[0].split("=", 1)[1]


def _token_do_email() -> str:
    from tjsp_cjsg.infra.ses.correio import memoria

    return memoria().ultimo_token()
