import json

from tjsp_cjsg.chat import erro_publico, mensagem


def test_ultimos_filtros_keep_the_class_from_the_tool():
    from tjsp_cjsg.casos_de_uso.consulta.contexto import limpar_filtros
    from tjsp_cjsg.casos_de_uso.consulta.resultado import ultimos_filtros

    payload = json.dumps(
        {
            "filtros": {"classe": "417", "classe_nome": "Apelação Criminal"},
            "decisoes": [{"processo": "1", "ementa": "ROUBO."}],
        }
    )

    filtros = limpar_filtros(ultimos_filtros({0: [payload]}, []))

    assert filtros == {"classe": "Apelação Criminal"}


def test_ultimas_decisoes_read_the_tool_result():
    from tjsp_cjsg.casos_de_uso.consulta.resultado import ultimas_decisoes

    payload = json.dumps(
        {
            "content": [
                {
                    "text": json.dumps(
                        {
                            "decisoes": [
                                {"processo": "1", "ementa": "ROUBO em domicílio."},
                            ]
                        }
                    )
                }
            ]
        }
    )

    decisoes = ultimas_decisoes({0: [payload]}, [])

    assert decisoes[0]["ementa"] == "ROUBO em domicílio."


def test_mensagem_asks_for_terms_from_the_file():
    text = mensagem("", "nexo causal e falha hospitalar")

    assert "termos jurídicos" in text
    assert "nexo causal e falha hospitalar" in text
    assert mensagem("só a pergunta", "") == "só a pergunta"


def test_erro_publico_hides_the_token_limit():
    message = erro_publico(RuntimeError("maximum token limit reached"))

    assert "longa demais" in message
    assert "http" not in message
    assert "longa demais" in erro_publico(RuntimeError("max_output_tokens_exceeded"))


def test_a_cut_tool_payload_still_keeps_the_finished_decisions():
    from tjsp_cjsg.casos_de_uso.consulta.resultado import ultima_consulta

    numero = "1532139-23.2023.8.26.0228"
    payload = json.dumps(
        {
            "total": 12108,
            "busca_ampla": True,
            "filtros": {"ementa": "roubo"},
            "decisoes": [
                {
                    "processo": numero,
                    "ementa": "APELAÇÃO CRIMINAL. Roubo tentado.",
                    "classe": "Apelação Criminal",
                },
                {
                    "processo": "0000000-00.2024.8.26.0000",
                    "ementa": "SEGUNDA que será cortada no meio da frase",
                },
            ],
        },
        ensure_ascii=False,
    )
    parcial = payload[: payload.rfind("SEGUNDA") + 3]

    consulta = ultima_consulta({0: [parcial[:400], parcial[400:]]}, [])

    assert consulta["total"] == 12108
    assert consulta["busca_ampla"] is True
    assert consulta["filtros"]["ementa"] == "roubo"
    assert len(consulta["decisoes"]) == 1
    assert consulta["decisoes"][0]["ementa"] == "APELAÇÃO CRIMINAL. Roubo tentado."
