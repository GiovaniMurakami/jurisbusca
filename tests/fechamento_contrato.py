"""Texto do fechamento. A função, a página, o prompt e o e2e repetem estas linhas."""

FRASE = (
    "Se quiser continuar nesta consulta, o próximo recorte muda só o que você indicar e mantém o tema."
)

BLOCO = "\n".join(
    [
        FRASE,
        "",
        "Próximos passos",
        "1. Período",
        "2. Classe",
        "3. Comarca",
        "4. Expressão mais específica",
    ]
)
