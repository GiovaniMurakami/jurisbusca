import json

from tjsp_cjsg.billing import registrar_mensagem
from tjsp_cjsg.casos_de_uso.consulta.contexto import montar_desfecho
from tjsp_cjsg.store import MemoryStore, get_store, set_store

from apoio import criar_conta, pedir


def setup_function():
    set_store(MemoryStore())


def test_the_site_counts_events_by_day_and_channel_without_who_visited():
    assert pedir("POST", "/eventos", {"evento": "visita", "canal": "instagram"})["statusCode"] == 204
    assert pedir("POST", "/eventos", {"evento": "visita", "canal": "email"})["statusCode"] == 204
    assert pedir("POST", "/eventos", {"evento": "comecar", "canal": "planeta"})["statusCode"] == 204
    recusado = pedir("POST", "/eventos", {"evento": "checkout"})

    itens = {item["sk"].split("#", 1)[1]: item["total"] for item in get_store().query_pk("METRICA")}

    assert itens == {"visita#instagram": 1, "visita#email": 1, "comecar#outro": 1}
    assert recusado["statusCode"] == 400
    assert all(set(item) == {"pk", "sk", "total", "ttl"} for item in get_store().query_pk("METRICA"))


def test_the_function_counts_the_opened_checkout():
    from tjsp_cjsg.composicao import casos

    casos.registrar_evento().executar("checkout", do_site=False)

    assert [item["sk"].split("#", 1)[1] for item in get_store().query_pk("METRICA")] == ["checkout#direto"]


def test_signup_records_the_campaign_and_referrer_without_query_strings():
    resposta = pedir(
        "POST",
        "/signup",
        {
            "email": "advogada@escritorio.adv.br",
            "password": "senha-forte",
            "aceite": True,
            "origem": {
                "utmSource": "email",
                "utmMedium": "prospeccao",
                "utmCampaign": "dezembro_trabalhista",
                "referrer": "https://mail.google.com/mail/u/0/?shva=1#inbox",
            },
        },
    )

    perfil = get_store().get("USER#advogada@escritorio.adv.br", "PROFILE")

    assert resposta["statusCode"] == 201
    assert perfil["origem"] == {
        "canal": "email",
        "utmSource": "email",
        "utmMedium": "prospeccao",
        "utmCampaign": "dezembro_trabalhista",
        "referrer": "mail.google.com/mail/u/0",
    }


def test_signup_from_instagram_or_internal_referrer_classifies_cleanly():
    pedir(
        "POST",
        "/signup",
        {
            "email": "insta@escritorio.adv.br",
            "password": "senha-forte",
            "aceite": True,
            "origem": {"utm_source": "instagram", "utm_campaign": "reel-horas-segundos", "referrer": "https://www.jurisbusca.com.br/"},
        },
    )

    perfil = get_store().get("USER#insta@escritorio.adv.br", "PROFILE")
    assert perfil["origem"] == {"canal": "instagram", "utmSource": "instagram", "utmCampaign": "reel-horas-segundos"}


def test_usage_tracks_sent_messages_last_activity_and_promotes_first_search():
    criar_conta("cliente@escritorio.adv.br")

    registrar_mensagem("cliente@escritorio.adv.br", busca=montar_desfecho("TJSP", "filtro", classe="Apelação"))
    perfil_filtro = get_store().get("USER#cliente@escritorio.adv.br", "PROFILE")
    assert perfil_filtro["mensagensEnviadas"] == 1
    assert perfil_filtro["primeiraBusca"]["status"] == "filtro"

    registrar_mensagem("cliente@escritorio.adv.br", busca=montar_desfecho("TRT2", "ok", total=18, ampla=True))
    registrar_mensagem("cliente@escritorio.adv.br", busca=montar_desfecho("TJPR", "vazia", total=0))

    perfil = get_store().get("USER#cliente@escritorio.adv.br", "PROFILE")
    consumos = get_store().query_pk("USER#cliente@escritorio.adv.br", "CONSUMO#")

    assert perfil["mensagensEnviadas"] == 3
    assert perfil["ultimaAtividadeEm"]
    assert perfil["primeiraBusca"]["tribunal"] == "TRT2"
    assert perfil["primeiraBusca"]["ramo"] == "trabalhista"
    assert perfil["primeiraBusca"]["status"] == "ok"
    assert perfil["primeiraBusca"]["total"] == 18
    assert sum(consumos[0]["buscas"].values()) == 3


def test_a_failed_attempt_before_a_reply_records_the_blocker_without_charging_credits():
    from tjsp_cjsg.composicao import casos

    criar_conta("travou@escritorio.adv.br")
    antes = get_store().get("USER#travou@escritorio.adv.br", "PROFILE")

    casos.registrar_mensagem().falhou("travou@escritorio.adv.br", "TJRS", "verificacao")

    depois = get_store().get("USER#travou@escritorio.adv.br", "PROFILE")
    consumos = get_store().query_pk("USER#travou@escritorio.adv.br", "CONSUMO#")

    assert int(depois.get("usadas") or 0) == int(antes.get("usadas") or 0)
    assert depois["primeiraBusca"]["tribunal"] == "TJRS"
    assert depois["primeiraBusca"]["status"] == "erro"
    assert depois["primeiraBusca"]["erro"] == "verificacao"
    assert any(chave.endswith("#TJRS#erro:verificacao") for chave in consumos[0]["buscas"])


def test_in_app_feedback_is_saved_validated_and_anonymized_when_the_account_leaves():
    sessao = criar_conta("autora@escritorio.adv.br")

    assert pedir("POST", "/feedback", {"mensagem": "oi"})["statusCode"] == 401
    assert pedir("POST", "/feedback", {"mensagem": "oi"}, cookie=sessao)["statusCode"] == 400

    criado = pedir(
        "POST",
        "/feedback",
        {"tipo": "tribunal", "mensagem": "Faltou o STJ para divergência entre turmas.", "tribunal": "TJSP"},
        cookie=sessao,
    )
    assert criado["statusCode"] == 201
    assert json.loads(criado["body"])["id"]

    itens = get_store().query_pk("FEEDBACK")
    assert len(itens) == 1
    assert itens[0]["email"] == "autora@escritorio.adv.br"
    assert itens[0]["tipo"] == "tribunal"
    assert itens[0]["tribunal"] == "TJSP"

    perfil = get_store().get("USER#autora@escritorio.adv.br", "PROFILE")
    perfil.pop("stripeCustomerId", None)
    get_store().put(perfil)
    assert pedir("DELETE", "/conta", {"password": "senha-forte"}, cookie=sessao)["statusCode"] == 204
    assert get_store().query_pk("FEEDBACK")[0]["email"] == ""


def test_the_panel_left_the_product_api():
    sessao = criar_conta("giovani.murakami07@gmail.com")

    assert pedir("GET", "/painel", cookie=sessao)["statusCode"] == 404
