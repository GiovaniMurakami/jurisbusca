"""O fechamento da conversa não pode sair da função, da página nem da instrução."""

from pathlib import Path

from tjsp_cjsg.casos_de_uso.consulta.resposta import _FECHAMENTO, incluir_ementas

BLOCO = _FECHAMENTO
FRASE = _FECHAMENTO.split("\n", 1)[0]

RAIZ = Path(__file__).resolve().parents[1]
NUMERO = "1532139-23.2023.8.26.0228"


def test_the_function_writes_the_close_when_the_model_stops():
    texto = incluir_ementas(
        f"Processo: {NUMERO}\nClasse: Apelação Criminal",
        [{"processo": NUMERO, "ementa": "APELAÇÃO CRIMINAL. Roubo tentado."}],
    )

    assert texto.endswith(BLOCO)
    assert texto.count("Próximos passos") == 1
    assert texto.index("Próximos passos") > texto.index("Ementa:")


def test_the_function_keeps_a_close_the_model_already_wrote():
    texto = incluir_ementas(
        "\n".join(
            [
                f"Processo: {NUMERO}",
                "Classe: Apelação Criminal",
                "",
                "Próximos passos",
                "1. Período",
                "2. Classe",
            ]
        ),
        [{"processo": NUMERO, "ementa": "APELAÇÃO CRIMINAL. Roubo tentado."}],
    )

    assert texto.count("Próximos passos") == 1
    assert texto.endswith("2. Classe")
    assert "Caso queira explorar mais julgados" not in texto
    assert texto.index("Próximos passos") > texto.index("Ementa:")


def test_the_function_keeps_a_warm_close_the_model_already_wrote():
    calor = (
        "Caso deseje explorar mais julgados ou refinar a busca, "
        "é possível ajustar os seguintes filtros e manter o tema desta consulta."
    )
    texto = incluir_ementas(
        "\n".join(
            [
                f"Processo: {NUMERO}",
                "Classe: Apelação Criminal",
                "",
                "Próximos passos",
                "",
                calor,
                "",
                "- Período: definir datas de início e fim para o julgamento.",
                "- Classe: Apelação Criminal ou Habeas Corpus.",
                "",
                "Se precisar de mais páginas ou ajustes, avise!",
            ]
        ),
        [{"processo": NUMERO, "ementa": "APELAÇÃO CRIMINAL. Roubo tentado."}],
    )

    assert texto.count("Próximos passos") == 1
    assert calor in texto
    assert "Habeas Corpus" in texto
    assert "Se precisar de mais páginas ou ajustes, avise!" in texto


def test_the_second_answer_keeps_the_steps_without_the_invitation():
    from tjsp_cjsg.casos_de_uso.consulta.contexto import _continuidade

    token = _continuidade.set(True)
    try:
        texto = incluir_ementas(
            f"Processo: {NUMERO}\nClasse: Apelação Criminal",
            [{"processo": NUMERO, "ementa": "APELAÇÃO CRIMINAL. Roubo tentado."}],
        )
    finally:
        _continuidade.reset(token)

    assert "Próximos passos" in texto
    assert "- Período" in texto
    assert "- Classe" in texto
    assert "- Expressão mais específica" in texto
    assert "Caso queira explorar mais julgados" not in texto
    assert "Se precisar de outro recorte, é só dizer." not in texto


def test_the_answer_states_the_query_the_relator_and_a_plural_change():
    from tjsp_cjsg.casos_de_uso.consulta.contexto import _anterior_ementa
    from tjsp_cjsg.casos_de_uso.consulta.resposta import _texto_da_consulta

    numero = "1501889-63.2022.8.26.0544"
    consulta = {
        "total": 12,
        "decisoes": [
            {
                "processo": numero,
                "ementa": "DANOS MORAIS. Indenização.",
                "classe": "Apelação Cível",
                "relator": "Ana Lima",
                "data_julgamento": "02/03/2024",
                "link": "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=1&cdForo=544&casChecked=true",
            }
        ],
        "filtros": {"ementa": "danos morais", "inicio": "01/01/2024", "fim": "31/12/2024"},
    }
    token = _anterior_ementa.set("dano moral")
    try:
        texto = incluir_ementas(
            _texto_da_consulta(consulta),
            consulta["decisoes"],
            total=12,
            mostradas=1,
            filtros=consulta["filtros"],
        )
    finally:
        _anterior_ementa.reset(token)

    assert 'Consulta no TJSP: ementa "danos morais"' in texto
    assert "julgamento de 01/01/2024 a 31/12/2024" in texto
    assert "página 1" in texto
    assert "Relator: Ana Lima" in texto
    assert "Singular e plural são consultas diferentes." in texto
    assert texto.index("Consulta no TJSP") < texto.index("Processo:")


def test_a_search_without_a_decision_stays_without_the_close():
    texto = incluir_ementas("A consulta não encontrou julgados com esses filtros.", [])

    assert "Próximos passos" not in texto
    assert FRASE not in texto


def test_an_empty_search_offers_another_cut_without_inventing_a_decision():
    from tjsp_cjsg.infra.api.leitura import resposta_lida

    vazio = resposta_lida(
        {"decisoes": [], "total": 0},
        {"ementa": "embriaguez", "inicio": "01/01/2024", "fim": "31/12/2024", "classe": "Apelação Criminal"},
    )
    fora = resposta_lida(
        {"decisoes": [], "total": 4},
        {"ementa": "dano moral", "excluir_classe": "Apelação Cível"},
    )

    assert "não encontrou julgados" in vazio
    assert "termo mais curto" in vazio
    assert "Próximos passos" not in vazio
    assert "1015366" not in vazio
    assert "dessa classe" in fora
    assert "qualquer classe" in fora
    assert "Próximos passos" not in fora


def test_the_same_close_stays_in_the_prompt_the_page_and_the_broad_notice():
    fontes = [
        RAIZ / "agent" / "system_prompt.txt",
        RAIZ / "web" / "src" / "formatAnswer.ts",
        RAIZ / "src" / "tjsp_cjsg" / "casos_de_uso" / "consulta" / "resposta.py",
        RAIZ / "src" / "tjsp_cjsg" / "infra" / "busca" / "pesquisa.py",
        RAIZ / "docs" / "decisoes.md",
        RAIZ / "AGENTS.md",
    ]

    for caminho in fontes:
        texto = caminho.read_text(encoding="utf-8")
        assert FRASE in texto, caminho.name
        for linha in (
            "Próximos passos",
            "- Período",
            "- Classe",
            "- Expressão mais específica",
            "Se precisar de outro recorte, é só dizer.",
        ):
            assert linha in texto, f"{caminho.name} perdeu {linha}"
