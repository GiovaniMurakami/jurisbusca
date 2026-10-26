"""Contrato das ferramentas expostas ao agente.

Cada site com leitura automática é uma ferramenta. A corte sai do nome,
não de um campo tribunal. Corte sem leitura não entra nesta lista.
"""

from __future__ import annotations

from dataclasses import dataclass

from tjsp_cjsg.dominio.entidade.corte import ESAJ, OUTRAS, TRTS, nome_tribunal

TARGET_NAME = "tjsp-cjsg"
HARNESS_TOOL_NAME = "tjsp"
TOOL_NAME = "buscar_tjsp"

_ORDEM = (
    "TJSP",
    "TJAC",
    "TJAL",
    "TJAM",
    "TJMS",
    "TJBA",
    "TJDFT",
    "TJES",
    "TJPA",
    "TJSC",
    *TRTS,
)
_SITES = {
    "TJBA": "https://jurisprudenciaws.tjba.jus.br",
    "TJDFT": "https://jurisdf.tjdft.jus.br",
    "TJES": "https://sistemas.tjes.jus.br/consulta-jurisprudencia",
    "TJPA": "https://jurisprudencia.tjpa.jus.br",
    "TJSC": "https://eproc1g.tjsc.jus.br",
}
_PAGINA_10 = {"TJSC", *TRTS}
_JT = "https://jurisprudencia.jt.jus.br"

_COMUM = (
    "Informe ao menos um entre livre, ementa e processo. "
    "tipo A é acórdão e tipo D é decisão monocrática. "
    "pagina vai de 1 a 3. "
    "Num recorte da mesma conversa, repita a ementa anterior inteira."
)
_LIVRE = {
    "type": "string",
    "description": (
        "Não use para o tema. Só para uma expressão literal no acórdão inteiro, "
        "com aspas verdadeiro. O tema, mesmo uma palavra, vai em ementa."
    ),
}
_EMENTA = {
    "type": "string",
    "description": (
        "Tema jurídico buscado na ementa. Na primeira busca, duas a quatro "
        "palavras, por exemplo erro médico oftalmológico. Se a pessoa só "
        "acrescentar um filtro na mesma conversa, repita a ementa anterior inteira. "
        "Não coloque período aqui: semana passada, mês passado e datas vão em inicio e fim."
    ),
}
_PROCESSO = {
    "type": "string",
    "description": "Número CNJ do processo, com ou sem pontuação.",
}
_ASPAS = {
    "type": "boolean",
    "description": "Quando verdadeiro, busca a expressão de livre entre aspas.",
}
_TIPO = {
    "type": "string",
    "description": "A para acórdãos ou D para decisões monocráticas. Padrão A.",
}
_CLASSE = {
    "classe": {
        "type": "string",
        "description": (
            "Nome ou código da classe no e-SAJ do TJSP. Exemplo: Apelação Criminal. "
            "Não coloque a classe na ementa. Num recorte, mantenha a ementa anterior."
        ),
    },
    "assunto": {
        "type": "string",
        "description": "Código do assunto no e-SAJ do TJSP.",
    },
    "orgao_julgador": {
        "type": "string",
        "description": "Código do órgão julgador no e-SAJ do TJSP.",
    },
    "comarca": {
        "type": "string",
        "description": "Código da comarca no e-SAJ do TJSP. Um código por vez.",
    },
}


@dataclass(frozen=True)
class Ferramenta:
    codigo: str
    nome: str
    descricao: str
    esquema: dict


def gateway_tool_name(nome: str) -> str:
    return f"{TARGET_NAME}___{nome}"


def _pagina(codigo: str) -> dict:
    tamanho = 10 if codigo in _PAGINA_10 else 20
    return {
        "type": "integer",
        "description": (
            f"Página da consulta, de 1 a 3. Cada página tem até {tamanho} decisões. "
            "Use 1, salvo quando a pessoa pedir a página seguinte."
        ),
    }


def _datas(codigo: str) -> dict:
    if codigo == "TJDFT":
        inicio = "Um único dia de julgamento, DD/MM/AAAA. fim repete a mesma data. Um intervalo não entra."
        fim = "O mesmo dia de inicio, DD/MM/AAAA."
    elif codigo in TRTS or codigo == "TJES":
        inicio = "Data inicial da juntada, DD/MM/AAAA. Exige fim."
        fim = "Data final da juntada, DD/MM/AAAA. Exige inicio."
    elif codigo == "TJSC":
        inicio = "Data inicial da decisão, DD/MM/AAAA. Exige fim."
        fim = "Data final da decisão, DD/MM/AAAA. Exige inicio."
    elif codigo == "TJPA":
        inicio = "Data inicial do julgamento, DD/MM/AAAA. Exige fim."
        fim = "Data final do julgamento, DD/MM/AAAA. Exige inicio."
    else:
        inicio = "Data inicial do julgamento, DD/MM/AAAA. Exige fim."
        fim = "Data final do julgamento, DD/MM/AAAA. Exige inicio."
    return {
        "inicio": {"type": "string", "description": inicio},
        "fim": {"type": "string", "description": fim},
    }


def _propriedades(codigo: str) -> dict:
    campos = {
        "livre": _LIVRE,
        "ementa": _EMENTA,
        "processo": _PROCESSO,
        "aspas": _ASPAS,
    }
    if codigo == "TJSP":
        campos.update(_CLASSE)
    campos.update(_datas(codigo))
    campos["tipo"] = _TIPO
    campos["pagina"] = _pagina(codigo)
    return campos


def _esquema(codigo: str) -> dict:
    return {
        "type": "object",
        "description": f"Filtros da consulta no {nome_tribunal(codigo)}.",
        "properties": _propriedades(codigo),
    }


def _site(codigo: str) -> str:
    if codigo in ESAJ:
        return ESAJ[codigo].base
    if codigo in TRTS:
        return _JT
    return _SITES[codigo]


def _descricao(codigo: str) -> str:
    nome = nome_tribunal(codigo)
    site = _site(codigo)
    tamanho = 10 if codigo in _PAGINA_10 else 20
    if codigo in ESAJ:
        origem = f"no e-SAJ do {nome}, em {site}"
    elif codigo in TRTS:
        origem = (
            f"do {nome} na consulta pública da jurisprudência nacional "
            f"da Justiça do Trabalho, em {site}"
        )
    else:
        origem = f"na consulta pública do {nome}, em {site}"
    if codigo == "TJSP":
        filtro = (
            "classe aceita o nome, como Apelação Criminal. "
            "assunto, orgao_julgador e comarca recebem o código do e-SAJ. "
            "Se só houver o nome da câmara ou da comarca, deixe o código vazio e ponha o nome na ementa. "
        )
    else:
        filtro = (
            "Classe, assunto, órgão e comarca por código não entram nesta corte: "
            "ponha o nome na ementa. "
        )
    if codigo == "TJDFT":
        periodo = (
            "inicio e fim só entram quando são o mesmo dia, no formato DD/MM/AAAA. "
            "Um intervalo não é enviado. "
        )
    elif codigo in TRTS or codigo == "TJES":
        periodo = "inicio e fim filtram a data de juntada, no formato DD/MM/AAAA, as duas juntas. "
    elif codigo == "TJSC":
        periodo = "inicio e fim filtram a data da decisão, no formato DD/MM/AAAA, as duas juntas. "
    elif codigo == "TJPA":
        periodo = "inicio e fim filtram a data do julgamento, no formato DD/MM/AAAA, as duas juntas. "
    else:
        periodo = "Datas no formato DD/MM/AAAA, as duas juntas. "
    juntada = "A data devolvida é a de juntada. " if codigo == "TJES" else ""
    return (
        f"Busca uma página de julgados de segundo grau {origem}. "
        f"A página tem até {tamanho} decisões. "
        f"{filtro}{periodo}{juntada}{_COMUM}"
    )


FERRAMENTAS = tuple(
    Ferramenta(
        codigo=codigo,
        nome=f"buscar_{codigo.lower()}",
        descricao=_descricao(codigo),
        esquema=_esquema(codigo),
    )
    for codigo in _ORDEM
)
_POR_NOME = {ferramenta.nome: ferramenta for ferramenta in FERRAMENTAS}
_POR_CODIGO = {ferramenta.codigo: ferramenta for ferramenta in FERRAMENTAS}

GATEWAY_TOOL_NAME = gateway_tool_name(TOOL_NAME)
TOOL_DESCRIPTION = _POR_NOME[TOOL_NAME].descricao
INPUT_SCHEMA = _POR_NOME[TOOL_NAME].esquema
ALLOWED_TOOLS = [
    forma
    for ferramenta in FERRAMENTAS
    for forma in (
        f"@{HARNESS_TOOL_NAME}/{gateway_tool_name(ferramenta.nome)}",
        f"{HARNESS_TOOL_NAME}/{gateway_tool_name(ferramenta.nome)}",
        gateway_tool_name(ferramenta.nome),
    )
]


def ferramenta_por_nome(nome: str) -> Ferramenta | None:
    return _POR_NOME.get(nome)


def ferramenta_por_codigo(codigo: str) -> Ferramenta | None:
    return _POR_CODIGO.get(codigo)


def ferramentas_aceitas() -> str:
    return ", ".join(ferramenta.nome for ferramenta in FERRAMENTAS)


def instrucao_da_corte(codigo: str) -> str:
    """Texto que o chat antepõe à pergunta para o agente escolher a ferramenta."""
    ferramenta = _POR_CODIGO.get(codigo)
    if ferramenta is not None:
        return (
            f"Busque no {nome_tribunal(codigo)}. "
            f"Chame a ferramenta {gateway_tool_name(ferramenta.nome)}."
        )
    corte = OUTRAS[codigo]
    return (
        f"A pessoa pediu o {corte.nome}. {corte.mensagem} "
        "Não há ferramenta dessa corte. Explique o limite e não cite julgado."
    )
