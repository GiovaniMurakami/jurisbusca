from tjsp_cjsg.store import MemoryStore, get_store, set_store

from apoio import criar_conta, pedir


def setup_function():
    set_store(MemoryStore())


def test_the_site_counts_events_by_day_and_channel_without_who_visited():
    assert pedir("POST", "/eventos", {"evento": "visita", "canal": "instagram"})["statusCode"] == 204
    assert pedir("POST", "/eventos", {"evento": "visita", "canal": "instagram"})["statusCode"] == 204
    assert pedir("POST", "/eventos", {"evento": "comecar", "canal": "planeta"})["statusCode"] == 204
    recusado = pedir("POST", "/eventos", {"evento": "checkout"})

    itens = {item["sk"].split("#", 1)[1]: item["total"] for item in get_store().query_pk("METRICA")}

    assert itens == {"visita#instagram": 2, "comecar#outro": 1}
    assert recusado["statusCode"] == 400
    assert all(set(item) == {"pk", "sk", "total", "ttl"} for item in get_store().query_pk("METRICA"))


def test_the_function_counts_the_opened_checkout():
    from tjsp_cjsg.composicao import casos

    casos.registrar_evento().executar("checkout", do_site=False)

    assert [item["sk"].split("#", 1)[1] for item in get_store().query_pk("METRICA")] == ["checkout#direto"]


def test_the_panel_left_the_product_api():
    sessao = criar_conta("giovani.murakami07@gmail.com")

    assert pedir("GET", "/painel", cookie=sessao)["statusCode"] == 404
