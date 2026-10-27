"""A frase da pessoa vira período e termo, sem deixar o ano na ementa."""

from datetime import date

from tjsp_cjsg.dominio.entidade.linguagem import entender

HOJE = date(2026, 10, 24)
SEMANA = {"ementa": "embriaguez", "inicio": "20/10/2026", "fim": "24/10/2026", "classe": "Apelação Criminal"}


def test_a_year_left_in_the_old_theme_is_removed():
    leitura = entender("em 2024", {"ementa": "embriaguez 2024", "inicio": "20/10/2026", "fim": "24/10/2026"}, HOJE)

    assert leitura["ementa"] == "embriaguez"
    assert leitura["inicio"] == "01/01/2024"


def test_a_year_replaces_the_previous_period_and_keeps_the_term():
    leitura = entender("em 2024", SEMANA, HOJE)

    assert leitura["ementa"] == "embriaguez"
    assert leitura["inicio"] == "01/01/2024"
    assert leitura["fim"] == "31/12/2024"
    assert leitura["classe"] == "Apelação Criminal"
    assert "2024" not in leitura["ementa"]


def test_the_person_can_name_the_term_and_the_year_in_one_sentence():
    frases = (
        "o filtro de data seria 2024 e o termo seria embriaguez",
        "nao, eu quero o termo embriaguez e a data de filtro é o ano de 2024",
        "embriaguez 2024",
    )

    for frase in frases:
        leitura = entender(frase, SEMANA, HOJE)
        assert leitura["ementa"] == "embriaguez", frase
        assert leitura["inicio"] == "01/01/2024", frase
        assert leitura["fim"] == "31/12/2024", frase
        assert leitura["classe"] == "", frase


def test_the_theme_survives_later_dates_in_the_same_conversation():
    from tjsp_cjsg.dominio.entidade.linguagem import ementa_no_fio

    frases = ["danos morais essa semana", "em 2024"]
    ementa = ementa_no_fio(frases, HOJE)
    leitura = entender(
        "primeiro de setembro de 2019",
        {"ementa": ementa, "classe": "Apelação Cível"},
        HOJE,
    )

    assert ementa == "danos morais"
    assert leitura["ementa"] == "danos morais"
    assert leitura["inicio"] == "01/09/2019"
    assert leitura["fim"] == "01/09/2019"
    assert leitura["classe"] == "Apelação Cível"


def test_the_first_of_september_is_that_day_and_keeps_the_theme():
    anterior = {"ementa": "danos morais", "classe": "Apelação Cível"}

    leitura = entender("primeiro de setembro de 2019", anterior, HOJE)

    assert leitura["ementa"] == "danos morais"
    assert leitura["classe"] == "Apelação Cível"
    assert leitura["inicio"] == "01/09/2019"
    assert leitura["fim"] == "01/09/2019"
    assert entender("1º de setembro de 2019", anterior, HOJE)["inicio"] == "01/09/2019"
    assert entender("danos morais no dia 1 de setembro de 2019", anterior, HOJE)["ementa"] == "danos morais"


def test_this_week_stays_out_of_the_theme():
    leitura = entender("danos morais essa semana", {}, HOJE)

    assert leitura["ementa"] == "danos morais"
    assert leitura["inicio"] == "19/10/2026"
    assert leitura["fim"] == "24/10/2026"


def test_last_week_keeps_the_previous_term_and_class():
    leitura = entender("da semana passada", {"ementa": "dano moral", "classe": "Apelação Cível"}, HOJE)

    assert leitura["ementa"] == "dano moral"
    assert leitura["classe"] == "Apelação Cível"
    assert leitura["inicio"] == "12/10/2026"
    assert leitura["fim"] == "18/10/2026"


def test_a_current_year_ends_today():
    leitura = entender("em 2026", SEMANA, HOJE)

    assert leitura["inicio"] == "01/01/2026"
    assert leitura["fim"] == "24/10/2026"


def test_a_future_year_is_not_a_period():
    assert entender("em 2030", SEMANA, HOJE) is None


def test_a_question_without_a_period_stays_with_the_model():
    assert entender("horas extras", {}, HOJE) is None
    assert entender("por que a busca deu isso?", SEMANA, HOJE) is None
    assert entender("próxima página", SEMANA, HOJE) is None
    assert entender("pode ser", SEMANA, HOJE) is None
    semana = entender("da semana passada", {}, HOJE)
    assert semana["ementa"] == ""
    assert semana["inicio"] == "12/10/2026"
    assert semana["fim"] == "18/10/2026"


def test_asking_for_the_results_repeats_the_last_search():
    leitura = entender("okay, quais foram os resultados?", SEMANA, HOJE)

    assert leitura["ementa"] == "embriaguez"
    assert leitura["inicio"] == "20/10/2026"
    assert leitura["fim"] == "24/10/2026"


def test_a_process_number_does_not_become_a_year():
    numero = "1500179-98.2026.8.26.0404"
    leitura = entender(numero, SEMANA, HOJE)

    assert leitura["processo"] == numero
    assert leitura["ementa"] == ""
    assert leitura["inicio"] == ""


def test_naming_only_the_term_keeps_the_period():
    leitura = entender("o termo seria embriaguez", SEMANA, HOJE)

    assert leitura["ementa"] == "embriaguez"
    assert leitura["inicio"] == "20/10/2026"
    assert leitura["fim"] == "24/10/2026"


def test_relative_days_and_months():
    assert entender("hoje", SEMANA, HOJE)["inicio"] == "24/10/2026"
    assert entender("ontem", SEMANA, HOJE)["inicio"] == "23/10/2026"
    assert entender("este mês", SEMANA, HOJE)["inicio"] == "01/10/2026"
    assert entender("mês passado", SEMANA, HOJE)["fim"] == "30/09/2026"
    assert entender("este ano", SEMANA, HOJE)["fim"] == "24/10/2026"
    assert entender("ano passado", SEMANA, HOJE)["inicio"] == "01/01/2025"
    um_ano = entender("Um ano", {"ementa": "contrato de trabalho"}, HOJE)
    assert um_ano["ementa"] == "contrato de trabalho"
    assert um_ano["inicio"] == "24/10/2025"
    assert um_ano["fim"] == "24/10/2026"
    seguinte = entender("também dissídio coletivo", um_ano, HOJE)
    assert seguinte["inicio"] == "24/10/2025"
    assert seguinte["fim"] == "24/10/2026"
    assert seguinte["ementa"] == "contrato de trabalho dissídio coletivo"
    bissexto = entender("um ano", {}, date(2024, 2, 29))
    assert bissexto["inicio"] == "01/03/2023"
    assert bissexto["fim"] == "29/02/2024"


def test_a_written_interval_can_arrive_reversed():
    leitura = entender("de 31/03/2024 a 01/01/2024", SEMANA, HOJE)

    assert leitura["inicio"] == "01/01/2024"
    assert leitura["fim"] == "31/03/2024"


def test_a_span_of_years_and_the_second_semester():
    anos = entender("de 2023 a 2024", SEMANA, HOJE)
    semestre = entender("segundo semestre de 2024", SEMANA, HOJE)
    meses = entender("de março a janeiro de 2024", SEMANA, HOJE)

    assert anos["inicio"] == "01/01/2023"
    assert anos["fim"] == "31/12/2024"
    assert semestre["inicio"] == "01/07/2024"
    assert meses["inicio"] == "01/01/2024"
    assert meses["fim"] == "31/03/2024"


def test_a_period_that_cannot_be_read_does_not_start_a_search():
    assert entender("", SEMANA, HOJE) is None
    assert entender("de 32/01/2024 a 01/02/2024", SEMANA, HOJE) is None
    assert entender("de 01/11/2026 a 30/11/2026", SEMANA, HOJE) is None
    assert entender("segundo semestre de 2030", SEMANA, HOJE) is None
    assert entender("de novembro a dezembro de 2030", SEMANA, HOJE) is None
    assert entender("em janeiro de 1980", SEMANA, HOJE) is None
    ano = entender("em 2024", {}, HOJE)
    assert ano["ementa"] == ""
    assert ano["inicio"] == "01/01/2024"
    assert ano["fim"] == "31/12/2024"


def test_a_month_written_without_de_keeps_the_theme():
    anterior = {"ementa": "dissidio coletivo"}

    for frase in ("setembro 2026", "setembro de 2026", "em setembro 2026"):
        leitura = entender(frase, anterior, HOJE)
        assert leitura["ementa"] == "dissidio coletivo", frase
        assert leitura["inicio"] == "01/09/2026", frase
        assert leitura["fim"] == "30/09/2026", frase


def test_a_month_and_a_semester_are_periods():
    janeiro = entender("em janeiro de 2024", SEMANA, HOJE)
    semestre = entender("primeiro semestre de 2024", SEMANA, HOJE)

    assert (janeiro["inicio"], janeiro["fim"]) == ("01/01/2024", "31/01/2024")
    assert (semestre["inicio"], semestre["fim"]) == ("01/01/2024", "30/06/2024")
    assert janeiro["ementa"] == "embriaguez"


def test_or_and_not_become_esaj_operators():
    ou = entender("dano moral ou dano material", {}, HOJE)
    nao = entender("conta banida não whatsapp", {}, HOJE)
    aspas = entender('"erro médico" ou negligência', {}, HOJE)
    recusa = entender("nao, eu quero o termo embriaguez e a data de filtro é o ano de 2024", SEMANA, HOJE)

    assert ou["ementa"] == "dano moral OU dano material"
    assert nao["ementa"] == "conta banida NÃO whatsapp"
    assert aspas["ementa"] == '"erro médico" OU negligência'
    assert recusa["ementa"] == "embriaguez"
    assert recusa["inicio"] == "01/01/2024"


def test_a_later_not_stays_on_the_theme_named_in_the_thread():
    from tjsp_cjsg.dominio.entidade.linguagem import ementa_no_fio

    frases = [
        "danos morais essa semana",
        "em 2024",
        "dano moral ou dano material",
        "não whatsapp",
        "qualquer classe menos apelação cível",
    ]

    assert ementa_no_fio(frases, HOJE) == "dano moral OU dano material NÃO whatsapp"


def test_not_keeps_the_previous_term_when_the_sentence_only_excludes():
    leitura = entender("não whatsapp", {"ementa": "conta banida", "classe": "Apelação Cível"}, HOJE)

    assert leitura["ementa"] == "conta banida NÃO whatsapp"
    assert leitura["classe"] == "Apelação Cível"


def test_a_word_that_is_not_a_class_becomes_not_in_the_ementa():
    from tjsp_cjsg.infra.api.fio import ler_pergunta

    leitura = ler_pergunta("conta banida menos whatsapp", {})

    assert leitura["ementa"] == "conta banida NÃO whatsapp"
    assert "excluir_classe" not in leitura


def test_dissidio_stays_in_the_ementa_outside_tjsp():
    from tjsp_cjsg.infra.api.fio import ler_pergunta

    leitura = ler_pergunta(
        "dissídio",
        {"ementa": "habeas corpus", "inicio": "01/01/2006", "fim": "31/01/2006", "classe": "Apelação Criminal"},
        "TRT22",
    )

    assert leitura["ementa"] == "dissídio"
    assert not leitura.get("classe")


def test_any_class_except_one_drops_that_class_and_keeps_the_theme():
    anterior = {
        "ementa": "danos morais",
        "classe": "Apelação Cível",
        "inicio": "01/09/2019",
        "fim": "30/09/2019",
    }

    leitura = entender("qualquer classe menos apelação cível", anterior, HOJE)

    assert leitura["ementa"] == "danos morais"
    assert leitura["classe"] == ""
    assert leitura["excluir_classe"] == "apelação cível"
    assert leitura["inicio"] == "01/09/2019"
    assert leitura["fim"] == "30/09/2019"


def test_a_later_period_keeps_the_excluded_class():
    anterior = {
        "ementa": "danos morais",
        "inicio": "01/09/2019",
        "fim": "30/09/2019",
        "excluir_classe": "Apelação Cível",
    }

    leitura = entender("em 2024", anterior, HOJE)

    assert leitura["ementa"] == "danos morais"
    assert leitura["classe"] == ""
    assert leitura["excluir_classe"] == "Apelação Cível"
    assert leitura["inicio"] == "01/01/2024"


def test_what_it_says_about_replaces_the_theme_and_keeps_the_period():
    leitura = entender("e o que diz sobre dano moral?", SEMANA, HOJE)

    assert leitura["ementa"] == "dano moral"
    assert leitura["inicio"] == "20/10/2026"
    assert leitura["fim"] == "24/10/2026"
    assert leitura["classe"] == ""
    assert leitura["tema"] == "dano moral"


def test_a_named_theme_replaces_the_previous_one():
    leitura = entender("horas extras", SEMANA, HOJE)

    assert leitura["ementa"] == "horas extras"
    assert leitura["inicio"] == "20/10/2026"
    assert leitura["fim"] == "24/10/2026"


def test_also_appends_the_term_and_keeps_the_class():
    leitura = entender("também volante", SEMANA, HOJE)

    assert leitura["ementa"] == "embriaguez volante"
    assert leitura["classe"] == "Apelação Criminal"
    assert leitura["inicio"] == "20/10/2026"


def test_also_appends_in_the_thread_theme():
    from tjsp_cjsg.dominio.entidade.linguagem import ementa_no_fio

    ementa = ementa_no_fio(["embriaguez em 2024", "também volante", "por que só esses?"], HOJE)

    assert ementa == "embriaguez volante"


def test_the_person_can_drop_the_date_filter():
    anterior = {"ementa": "inocente preso", "inicio": "01/02/2026", "fim": "28/02/2026", "classe": "Habeas Corpus"}
    frases = (
        "sem filtro de data",
        "ignora o filtro de data",
        "pode ignorar a data",
        "sem período",
        "tira a data",
        "qualquer data",
        "não quero filtro de data",
        "deixa sem data",
        "tira esse intervalo",
        "sem intervalo",
        "ignora o intervalo",
    )

    for frase in frases:
        leitura = entender(frase, anterior, HOJE)
        assert leitura["ementa"] == "inocente preso", frase
        assert leitura["inicio"] == "", frase
        assert leitura["fim"] == "", frase
        assert leitura["classe"] == "Habeas Corpus", frase
        assert leitura["sem_data"] == "1", frase


def test_the_filter_stage_waits_and_a_complete_phrase_searches():
    from tjsp_cjsg.dominio.entidade.linguagem import intencao

    anterior = {"ementa": "inocente preso", "inicio": "01/02/2026", "fim": "28/02/2026"}

    assert intencao("inocente preso", {}, "filtro", HOJE) == "filtro"
    assert intencao("inocente preso em janeiro de 2026", {}, "filtro", HOJE) == "pesquisa"
    assert intencao("em fevereiro", anterior, "filtro", HOJE) == "filtro"
    assert intencao("tira esse intervalo", anterior, "filtro", HOJE) == "filtro"
    assert intencao("pode pesquisar", anterior, "filtro", HOJE) == "pesquisa"
    assert intencao("sim", anterior, "filtro", HOJE) == "pesquisa"
    assert intencao("28 de fevereiro de 2001", {}, "filtro", HOJE) == "pesquisa"
    assert intencao("em 2024", anterior, "pesquisa", HOJE) == "pesquisa"
    assert intencao("tira esse intervalo", anterior, "pesquisa", HOJE) == "pesquisa"
    assert intencao("por que a busca ficou assim?", anterior, "pesquisa", HOJE) == "modelo"
    assert intencao("próxima página", anterior, "pesquisa", HOJE) == "modelo"


def test_a_new_year_still_wins_when_the_person_drops_the_old_date():
    leitura = entender("ignora a data e busca em 2024", SEMANA, HOJE)

    assert leitura["ementa"] == "embriaguez"
    assert leitura["inicio"] == "01/01/2024"
    assert leitura["fim"] == "31/12/2024"
    assert "sem_data" not in leitura


def test_a_bare_month_uses_the_year_already_in_the_thread():
    anterior = {"ementa": "dano moral", "inicio": "01/01/2026", "fim": "31/01/2026"}

    leitura = entender("e em fevereiro, inocente preso", anterior, HOJE)

    assert leitura["ementa"] == "inocente preso"
    assert leitura["inicio"] == "01/02/2026"
    assert leitura["fim"] == "28/02/2026"
    assert "fevereiro" not in leitura["ementa"]


def test_a_reference_to_the_theme_does_not_replace_it():
    from tjsp_cjsg.dominio.entidade.linguagem import ementa_do_fio, tema_dito

    frases = [
        "homicidio habeas corpus",
        "estou com um caso aqui de um cliente que ja foi declarado inocente porem ainda está aprisionado",
        "e sobre esse tema aqui em sao paulo?",
    ]

    assert tema_dito("e sobre esse tema aqui em sao paulo?", HOJE) == ""
    assert ementa_do_fio(frases, "inocente preso", HOJE) == "inocente preso"
    janeiro = entender("em janeiro de 2026", {"ementa": "inocente preso"}, HOJE)
    assert janeiro["ementa"] == "inocente preso"
    assert janeiro["inicio"] == "01/01/2026"
    assert janeiro["fim"] == "31/01/2026"


def test_also_appends_to_the_theme_of_the_thread_not_the_month():
    from tjsp_cjsg.dominio.entidade.linguagem import ementa_do_fio

    frases = [
        "homicidio habeas corpus",
        "estou com um caso de um cliente que ja foi considerado inocente porem ainda esta aprisionado",
        "e sobre esse tema aqui em sao paulo?",
        "em janeiro de 2026",
        "e em fevereiro, inocente preso",
    ]
    ementa = ementa_do_fio(frases, "inocente preso", HOJE)
    leitura = entender(
        "também responsabilidade civil do Estado",
        {"ementa": ementa, "inicio": "01/02/2026", "fim": "28/02/2026"},
        HOJE,
    )
    limpo = entender("sem filtro de data", leitura, HOJE)

    assert ementa == "inocente preso"
    assert leitura["ementa"] == "inocente preso responsabilidade civil Estado"
    assert "fevereiro" not in leitura["ementa"]
    assert limpo["inicio"] == ""
    assert limpo["fim"] == ""
    assert limpo["ementa"] == leitura["ementa"]


def test_a_date_alone_does_not_invent_a_theme():
    sozinha = entender("28 de fevereiro de 2001", {}, HOJE)
    com_tema = entender("28 de fevereiro de 2001", {"ementa": "danos morais"}, HOJE)

    assert sozinha["ementa"] == ""
    assert sozinha["inicio"] == "28/02/2001"
    assert sozinha["fim"] == "28/02/2001"
    assert com_tema["ementa"] == "danos morais"
    assert com_tema["inicio"] == "28/02/2001"
