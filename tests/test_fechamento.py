"""O fechamento da conversa não pode sair da função, da página nem da instrução."""

from pathlib import Path

from tjsp_cjsg.infra.api.chat import _FECHAMENTO, incluir_ementas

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


def test_a_search_without_a_decision_stays_without_the_close():
    texto = incluir_ementas("A consulta não encontrou julgados com esses filtros.", [])

    assert "Próximos passos" not in texto
    assert FRASE not in texto


def test_the_same_close_stays_in_the_prompt_the_page_and_the_broad_notice():
    fontes = [
        RAIZ / "agent" / "system_prompt.txt",
        RAIZ / "web" / "src" / "formatAnswer.ts",
        RAIZ / "src" / "tjsp_cjsg" / "infra" / "api" / "chat.py",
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
            "- Comarca",
            "- Expressão mais específica",
            "Se precisar de outro recorte, é só dizer.",
        ):
            assert linha in texto, f"{caminho.name} perdeu {linha}"
