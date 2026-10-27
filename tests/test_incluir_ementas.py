from tjsp_cjsg.chat import incluir_ementas


def test_incluir_ementas_places_the_summary_under_the_cited_case():
    texto = incluir_ementas(
        "Processo: 1502066-95.2024.8.26.0628\nClasse: Apelação Criminal",
        [
            {
                "processo": "1502066-95.2024.8.26.0628",
                "ementa": "APELAÇÃO CRIMINAL. Roubo tentado. Condenação mantida.",
                "link": "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=1&cdForo=0&casChecked=true",
            }
        ],
    )

    linhas = texto.split("\n")
    assert linhas[1].startswith("Ementa: APELAÇÃO CRIMINAL.")
    assert "Condenação mantida." in linhas[1]


def test_incluir_ementas_keeps_a_summary_already_present():
    ementa = "APELAÇÃO CRIMINAL. Roubo tentado."
    texto = incluir_ementas(
        f"Processo: 1\nEmenta: {ementa}",
        [{"processo": "1", "ementa": ementa}],
    )

    assert texto.count("Roubo tentado.") == 1


def test_incluir_ementas_keeps_the_long_text_on_one_line_after_the_summary():
    resumo = "DIREITO PENAL. APELAÇÃO CRIMINAL. Embriaguez ao volante."
    corpo = "1. CASO EM EXAME: " + ("Apelação criminal interposta pelo réu. " * 30)
    ementa = f"{resumo} {corpo}"
    texto = incluir_ementas(
        f"Processo: 0002026-05.2016.8.01.0002\nEmenta: {resumo}\n{corpo}",
        [{"processo": "0002026-05.2016.8.01.0002", "ementa": ementa}],
    )

    linhas = [linha for linha in texto.split("\n") if linha.startswith("Ementa:")]
    assert linhas == ["Ementa: " + " ".join(ementa.split())]
    assert texto.count("CASO EM EXAME") == 1


def _ementa_longa(processo: str, abertura: str) -> str:
    miolo = "Texto da ementa repetido para ficar longo. " * 12
    return (
        f"{abertura} {miolo}"
        f"(TJSP; Apelação {processo}; Relator (a): Nome; "
        f"Órgão Julgador: 1ª Câmara; Data do Julgamento: 23/10/2026)"
    )


def test_incluir_ementas_keeps_each_summary_with_its_case():
    primeira = _ementa_longa(
        "1532139-23.2023.8.26.0228",
        "APELAÇÃO CRIMINAL. DIREÇÃO DE VEÍCULO. 3. RECURSO IMPROVIDO.",
    )
    segunda = _ementa_longa(
        "1145600-02.2025.8.26.0053",
        "Apelação Cível. Direito Processual Civil. Concurso público.",
    )
    texto = incluir_ementas(
        "\n".join(
            [
                "Processo: 1532139-23.2023.8.26.0228",
                "Ementa: APELAÇÃO CRIMINAL.",
                primeira,
                "**Classe:** Apelação Criminal **Órgão Julgador:** 14ª Câmara de Direito Criminal",
                "",
                "Processo: 1145600-02.2025.8.26.0053",
                "Ementa: Apelação Cível.",
                segunda,
                "Classe: Apelação Cível",
            ]
        ),
        [
            {"processo": "1532139-23.2023.8.26.0228", "ementa": primeira},
            {"processo": "1145600-02.2025.8.26.0053", "ementa": segunda},
        ],
    )

    linhas = texto.split("\n")
    primeira_linha = linhas.index("Processo: 1532139-23.2023.8.26.0228")
    segunda_linha = linhas.index("Processo: 1145600-02.2025.8.26.0053")
    assert linhas[primeira_linha + 1] == f"Ementa: {primeira}"
    assert linhas[segunda_linha + 1] == f"Ementa: {segunda}"
    assert primeira_linha < segunda_linha
    assert "**Classe:**" in linhas[primeira_linha + 2]
    assert linhas[segunda_linha + 2] == "Classe: Apelação Cível"
    assert texto.count("RECURSO IMPROVIDO") == 1
    assert texto.count("Concurso público") == 1


def test_incluir_ementas_keeps_the_summary_with_the_number_and_the_next_steps():
    numero = "1532139-23.2023.8.26.0228"
    texto = incluir_ementas(
        "\n".join(
            [
                f"1. {numero}",
                "Classe: Apelação Criminal",
                "Ementa: Resumo escrito pelo modelo.",
                "",
                "Próximos passos",
                "1. Período",
                "2. Classe",
            ]
        ),
        [{"processo": numero, "ementa": "APELAÇÃO CRIMINAL. Roubo tentado. Condenação mantida."}],
    )

    linhas = texto.split("\n")
    assert linhas[1] == "Ementa: APELAÇÃO CRIMINAL. Roubo tentado. Condenação mantida."
    assert "Resumo escrito pelo modelo." not in texto
    assert linhas[-3:] == ["Próximos passos", "1. Período", "2. Classe"]
    assert texto.count("Ementa:") == 1


def test_incluir_ementas_drops_a_summary_left_after_the_next_steps():
    numero = "1532139-23.2023.8.26.0228"
    oficial = "APELAÇÃO CRIMINAL. Roubo tentado. Condenação mantida."
    texto = incluir_ementas(
        "\n".join(
            [
                f"Processo: {numero}",
                "Classe: Apelação Criminal",
                "",
                "Próximos passos",
                "1. Período",
                "",
                "Ementa: Resumo que não é o texto do tribunal.",
            ]
        ),
        [{"processo": numero, "ementa": oficial}],
    )

    linhas = texto.split("\n")
    assert linhas[1] == f"Ementa: {oficial}"
    assert "Resumo que não é o texto do tribunal." not in texto
    assert "Próximos passos" in linhas
    assert linhas.index("Próximos passos") > linhas.index(f"Ementa: {oficial}")


def test_incluir_ementas_says_the_court_total_instead_of_the_sample():
    numero = "1532139-23.2023.8.26.0228"
    texto = incluir_ementas(
        f"Encontrei 5 decisões para o termo.\n\nProcesso: {numero}\nClasse: Apelação Criminal",
        [{"processo": numero, "ementa": "APELAÇÃO CRIMINAL. Roubo tentado."}],
        total=12108,
        mostradas=5,
    )

    assert "Encontrei 12.108 decisões para o termo." in texto
    assert "Encontrei 5 decisões" not in texto
    assert "As 5 decisões abaixo são uma amostra." in texto
    assert texto.index("12.108") < texto.index("Processo:")


def test_incluir_ementas_keeps_a_total_the_model_already_wrote():
    numero = "1532139-23.2023.8.26.0228"
    texto = incluir_ementas(
        "\n".join(
            [
                "A consulta encontrou 12.108 julgados. As 5 decisões abaixo são uma amostra.",
                f"Processo: {numero}",
            ]
        ),
        [{"processo": numero, "ementa": "APELAÇÃO CRIMINAL. Roubo tentado."}],
        total=12108,
        mostradas=5,
    )

    assert texto.count("12.108") == 1
    assert texto.count("amostra") == 1


def test_incluir_ementas_leaves_a_complete_page_alone():
    numero = "1532139-23.2023.8.26.0228"
    texto = incluir_ementas(
        f"Encontrei 1 decisão.\n\nProcesso: {numero}",
        [{"processo": numero, "ementa": "APELAÇÃO CRIMINAL. Roubo tentado."}],
        total=1,
        mostradas=1,
    )

    assert texto.startswith("Encontrei 1 decisão.")
    assert "amostra" not in texto


def test_incluir_ementas_says_the_search_is_broad_and_suggests_terms():
    primeira = "1532139-23.2023.8.26.0228"
    segunda = "1145600-02.2025.8.26.0053"
    texto = incluir_ementas(
        f"Processo: {primeira}\n\nProcesso: {segunda}",
        [
            {
                "processo": primeira,
                "ementa": "ROUBO majorado. Negativação indevida. Condenação mantida.",
                "classe": "Apelação Cível",
            },
            {
                "processo": segunda,
                "ementa": "ROUBO majorado. Negativação indevida. Absolvição reformada.",
                "classe": "Apelação Cível",
            },
        ],
        total=1649239,
        mostradas=2,
        filtros={"ementa": "roubo"},
        ampla=True,
    )

    abertura = texto.split("\n", 1)[0]
    assert abertura.startswith(
        "A busca é ampla. Encontrei 1.649.239 julgados, então as 2 decisões abaixo são uma amostra."
    )
    assert "Para restringir" in abertura
    assert "majorado" in abertura
    assert "negativação" in abertura
    assert texto.index("A busca é ampla") < texto.index("Processo:")


def test_incluir_ementas_suggests_a_cut_from_the_decisions():
    primeira = "1532139-23.2023.8.26.0228"
    segunda = "1145600-02.2025.8.26.0053"
    texto = incluir_ementas(
        f"Processo: {primeira}\n\nProcesso: {segunda}",
        [
            {
                "processo": primeira,
                "ementa": "ROUBO majorado por arma de fogo. Condenação mantida.",
                "classe": "Apelação Criminal",
                "comarca": "Campinas",
                "data_julgamento": "02/03/2024",
            },
            {
                "processo": segunda,
                "ementa": "ROUBO majorado por arma de fogo. Absolvição reformada.",
                "classe": "Apelação Criminal",
                "comarca": "Campinas",
                "data_julgamento": "11/11/2025",
            },
        ],
        total=80,
        mostradas=2,
        filtros={"ementa": "roubo"},
    )

    assert "o ano de 2025" in texto
    assert "- Classe: Apelação Criminal." in texto
    assert "- Comarca" not in texto
    assert "majorado" in texto
    assert texto.count("Próximos passos") == 1


def test_incluir_ementas_rebuilds_the_answer_when_generation_hits_the_limit():
    from tjsp_cjsg.casos_de_uso.consulta.resposta import _texto_da_consulta

    numero = "1532139-23.2023.8.26.0228"
    consulta = {
        "total": 12108,
        "decisoes": [
            {
                "processo": numero,
                "ementa": "APELAÇÃO CRIMINAL. Roubo tentado.",
                "classe": "Apelação Criminal",
                "orgao_julgador": "7ª Câmara",
                "data_julgamento": "23/10/2026",
                "comarca": "Orlândia",
                "link": "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=1&cdForo=0&casChecked=true",
            }
        ],
        "filtros": {"ementa": "roubo"},
    }
    texto = incluir_ementas(
        _texto_da_consulta(consulta),
        consulta["decisoes"],
        total=consulta["total"],
        mostradas=1,
        filtros=consulta["filtros"],
    )

    assert "A consulta encontrou 12.108 julgados." in texto
    assert f"Processo: {numero}" in texto
    assert "Ementa: APELAÇÃO CRIMINAL. Roubo tentado." in texto
    assert "cdForo=0" in texto
    assert "- Classe: Apelação Criminal." in texto
    assert "- Comarca" not in texto
    assert "longa demais" not in texto


def test_incluir_ementas_writes_the_next_steps_when_the_model_stops():
    numero = "1532139-23.2023.8.26.0228"
    texto = incluir_ementas(
        f"Processo: {numero}\nClasse: Apelação Criminal",
        [{"processo": numero, "ementa": "APELAÇÃO CRIMINAL. Roubo tentado."}],
    )

    from tjsp_cjsg.casos_de_uso.consulta.resposta import _FECHAMENTO

    assert texto.endswith(_FECHAMENTO)
    assert texto.count("Próximos passos") == 1


def test_incluir_ementas_keeps_the_official_summary_when_the_model_omits_it():
    numero = "1532139-23.2023.8.26.0228"
    ementa = "APELAÇÃO CRIMINAL. Roubo tentado."
    texto = incluir_ementas(
        "A consulta não citou processo.\n\nPróximos passos\n1. Período",
        [
            {
                "processo": numero,
                "ementa": ementa,
                "link": "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=1",
            }
        ],
    )

    assert f"Ementa: {ementa}" in texto
    assert f"Processo: {numero}" in texto
    assert texto.count("Próximos passos") == 1
    assert texto.index(f"Ementa: {ementa}") < texto.index("Próximos passos")


def test_incluir_ementas_drops_the_copy_written_in_the_paragraph():
    ementa = "APELAÇÃO CRIMINAL. Roubo tentado. Condenação mantida."
    texto = incluir_ementas(
        f"Processo: 1. {ementa}\nEmenta: {ementa}\nEmenta: {ementa}",
        [{"processo": "1", "ementa": ementa}],
    )

    assert texto.count(ementa) == 1
    assert texto.split("\n")[0] == "Processo: 1"
