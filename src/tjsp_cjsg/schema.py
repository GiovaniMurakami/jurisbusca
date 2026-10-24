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
    "Busca uma página de julgados de segundo grau. "
    "Sem tribunal, a busca é o e-SAJ do TJSP. "
    "tribunal recebe a sigla da corte, como TJSP, TJBA ou TRT15. "
    "Código desconhecido devolve a lista aceita. "
    "TJAC, TJAL, TJAM e TJMS usam o e-SAJ do respectivo estado. "
    "TJBA, TJDFT, TJES, TJPA e TJSC têm leitura da consulta pública da corte. "
    "TRT15 é o Tribunal Regional do Trabalho da 15ª Região, pela consulta pública "
    "da jurisprudência nacional da Justiça do Trabalho. "
    "Nas outras siglas a ferramenta explica o limite da página pública. "
    "No e-SAJ a página tem até 20 decisões; no TRT15, até 10. "
    "Informe ao menos um entre livre, ementa e processo. "
    "Datas no formato DD/MM/AAAA, as duas juntas. No TRT15 elas filtram a juntada. "
    "classe, assunto, orgao_julgador e comarca por código valem só no TJSP. "
    "classe aceita o nome, como Apelação Criminal. "
    "Num recorte da mesma conversa, repita a ementa anterior inteira e o tribunal. "
    "Se só houver o nome da câmara ou da comarca, deixe o código vazio e ponha o nome na ementa. "
    "tipo A é acórdão e tipo D é decisão monocrática. "
    "pagina vai de 1 a 3."
)

INPUT_SCHEMA = {
    "type": "object",
    "description": "Filtros da consulta de jurisprudência.",
    "properties": {
        "tribunal": {
            "type": "string",
            "description": (
                "Sigla da corte, como TJSP ou TJBA. "
                "Vazio é o TJSP. Código desconhecido devolve a lista aceita."
            ),
        },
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
