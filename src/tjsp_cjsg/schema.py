"""Contrato da ferramenta exposta ao agente."""

TOOL_NAME = "buscar_jurisprudencia"
TARGET_NAME = "tjsp-cjsg"
GATEWAY_TOOL_NAME = f"{TARGET_NAME}___{TOOL_NAME}"
HARNESS_TOOL_NAME = "tjsp"
ALLOWED_TOOLS = [
    f"@{HARNESS_TOOL_NAME}/{GATEWAY_TOOL_NAME}",
    f"{HARNESS_TOOL_NAME}/{GATEWAY_TOOL_NAME}",
    GATEWAY_TOOL_NAME,
]

TOOL_DESCRIPTION = (
    "Busca uma página de julgados de segundo grau no e-SAJ do TJSP "
    "(https://esaj.tjsp.jus.br/cjsg/consultaCompleta.do). "
    "Devolve no máximo 20 decisões, com número, relator, órgão, datas e ementa. "
    "Informe ao menos um entre livre, ementa e processo. "
    "Datas no formato DD/MM/AAAA, as duas juntas. "
    "classe aceita o nome, como Apelação Criminal. "
    "Num recorte da mesma conversa, repita a ementa anterior inteira. "
    "comarca e orgao_julgador são códigos internos do e-SAJ: se só houver o nome, "
    "deixe o código vazio e ponha o nome em livre. "
    "tipo A é acórdão e tipo D é decisão monocrática. "
    "pagina vai de 1 a 3."
)

INPUT_SCHEMA = {
    "type": "object",
    "description": "Filtros da consulta de jurisprudência do TJSP.",
    "properties": {
        "livre": {
            "type": "string",
            "description": (
                "Texto buscado no acórdão inteiro. Só use para uma expressão literal. "
                "Para o tema do caso, use ementa."
            ),
        },
        "ementa": {
            "type": "string",
            "description": (
                "Tema jurídico buscado na ementa. Na primeira busca, duas a quatro "
                "palavras, por exemplo erro médico oftalmológico. Se a pessoa só "
                "acrescentar um filtro na mesma conversa, repita a ementa anterior inteira."
            ),
        },
        "processo": {
            "type": "string",
            "description": "Número CNJ do processo, com ou sem pontuação.",
        },
        "aspas": {
            "type": "boolean",
            "description": "Quando verdadeiro, busca a expressão de livre entre aspas.",
        },
        "classe": {
            "type": "string",
            "description": (
                "Nome ou código da classe no e-SAJ. Exemplo: Apelação Criminal. "
                "Não coloque a classe na ementa. Num recorte, mantenha a ementa anterior."
            ),
        },
        "assunto": {
            "type": "string",
            "description": "Código do assunto no e-SAJ.",
        },
        "orgao_julgador": {
            "type": "string",
            "description": "Código do órgão julgador no e-SAJ.",
        },
        "comarca": {
            "type": "string",
            "description": "Código da comarca no e-SAJ. Um código por vez.",
        },
        "inicio": {
            "type": "string",
            "description": "Data inicial do julgamento, DD/MM/AAAA. Exige fim.",
        },
        "fim": {
            "type": "string",
            "description": "Data final do julgamento, DD/MM/AAAA. Exige inicio.",
        },
        "tipo": {
            "type": "string",
            "description": "A para acórdãos ou D para decisões monocráticas. Padrão A.",
        },
        "pagina": {
            "type": "integer",
            "description": "Página da consulta, de 1 a 3. Cada página tem até 20 decisões.",
        },
    },
}
