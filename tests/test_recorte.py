from tjsp_cjsg.casos_de_uso.consulta.recorte import aplicar_recorte, recorte_informado


def test_an_unknown_body_does_not_become_a_filter():
    assert recorte_informado(None) is None
    assert recorte_informado({}) is None
    assert recorte_informado({"outro": True, "pagina": True}) is None
    assert recorte_informado({"inicio": "  ", "pagina": "x"}) is None
    assert recorte_informado({"pagina": 9}) is None


def test_the_button_keeps_the_saved_filter_and_changes_one_field():
    pedido = recorte_informado(
        {
            "repetir": True,
            "sem_periodo": True,
            "qualquer_classe": False,
            "classe": "Apelação Cível",
            "acrescentar": "plataforma",
            "pagina": 2,
            "ementa": "x" * 600,
        }
    )
    assert pedido is not None
    assert pedido["pagina"] == "2"
    assert len(pedido["ementa"]) == 500

    filtros = {
        "ementa": "dano moral",
        "inicio": "01/01/2024",
        "fim": "31/12/2024",
        "classe": "Agravo",
        "excluir_classe": "Apelação",
        "livre": "",
        "processo": "",
    }
    assert aplicar_recorte({"sem_periodo": True}, filtros)["inicio"] == ""
    assert aplicar_recorte({"sem_periodo": True}, filtros)["sem_data"] == "1"
    sem_classe = aplicar_recorte({"qualquer_classe": True}, filtros)
    assert sem_classe["classe"] == ""
    assert "excluir_classe" not in sem_classe
    classe = aplicar_recorte({"classe": "Apelação Cível"}, filtros)
    assert classe["classe"] == "Apelação Cível"
    assert "excluir_classe" not in classe
    datas = aplicar_recorte({"inicio": "01/02/2024", "fim": "28/02/2024"}, filtros)
    assert datas["inicio"] == "01/02/2024"
    assert "sem_data" not in datas
    assert aplicar_recorte({"ementa": "lucros cessantes"}, filtros)["ementa"] == "lucros cessantes"
    assert aplicar_recorte({"acrescentar": "plataforma"}, filtros)["ementa"] == "dano moral plataforma"
    assert aplicar_recorte({"acrescentar": "plataforma"}, {"ementa": ""})["ementa"] == "plataforma"
    assert aplicar_recorte({"pagina": "3", "repetir": True}, filtros)["pagina"] == "3"
    assert aplicar_recorte({"inicio": "01/01/2024"}, filtros)["fim"] == "31/12/2024"
