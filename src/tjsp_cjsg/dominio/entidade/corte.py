"""Cortes aceitas na consulta.

O e-SAJ e o TRT-15 têm cliente próprio. As outras cortes ficam em OUTRAS:
as que têm leitura devolvem decisão; as demais explicam o limite da página pública.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

TRT15 = "TRT15"


@dataclass(frozen=True)
class Esaj:
    codigo: str
    nome: str
    base: str


@dataclass(frozen=True)
class Outra:
    codigo: str
    nome: str
    sistema: str
    mensagem: str = ""


ESAJ: dict[str, Esaj] = {
    "TJSP": Esaj(
        "TJSP",
        "Tribunal de Justiça de São Paulo",
        "https://esaj.tjsp.jus.br/cjsg",
    ),
    "TJAC": Esaj(
        "TJAC",
        "Tribunal de Justiça do Acre",
        "https://esaj.tjac.jus.br/cjsg",
    ),
    "TJAL": Esaj(
        "TJAL",
        "Tribunal de Justiça de Alagoas",
        "https://www2.tjal.jus.br/cjsg",
    ),
    "TJAM": Esaj(
        "TJAM",
        "Tribunal de Justiça do Amazonas",
        "https://consultasaj.tjam.jus.br/cjsg",
    ),
    "TJMS": Esaj(
        "TJMS",
        "Tribunal de Justiça de Mato Grosso do Sul",
        "https://esaj.tjms.jus.br/cjsg",
    ),
}


def _pendente(nome: str) -> str:
    return (
        f"A consulta pública do {nome} ainda está fora da leitura automática. "
        "A busca não inventa julgado dessa corte."
    )


def _verificacao(nome: str) -> str:
    return (
        f"A consulta pública do {nome} pede um código de verificação. "
        "A leitura automática para nessa etapa."
    )


OUTRAS: dict[str, Outra] = {
    "TJAP": Outra("TJAP", "Tribunal de Justiça do Amapá", "bloqueada", _verificacao("TJAP")),
    "TJBA": Outra("TJBA", "Tribunal de Justiça do Estado da Bahia", "ba"),
    "TJCE": Outra(
        "TJCE",
        "Tribunal de Justiça do Estado do Ceará",
        "bloqueada",
        "A consulta pública do TJCE não devolve a lista de decisões para a leitura automática.",
    ),
    "TJDFT": Outra(
        "TJDFT",
        "Tribunal de Justiça do Distrito Federal e dos Territórios",
        "df",
    ),
    "TJES": Outra("TJES", "Tribunal de Justiça do Estado do Espírito Santo", "es"),
    "TJGO": Outra("TJGO", "Tribunal de Justiça do Estado de Goiás", "pendente", _pendente("TJGO")),
    "TJMA": Outra("TJMA", "Tribunal de Justiça do Estado do Maranhão", "bloqueada", _verificacao("TJMA")),
    "TJMG": Outra("TJMG", "Tribunal de Justiça do Estado de Minas Gerais", "bloqueada", _verificacao("TJMG")),
    "TJMT": Outra("TJMT", "Tribunal de Justiça do Estado de Mato Grosso", "pendente", _pendente("TJMT")),
    "TJPA": Outra("TJPA", "Tribunal de Justiça do Estado do Pará", "pa"),
    "TJPB": Outra("TJPB", "Tribunal de Justiça do Estado da Paraíba", "pendente", _pendente("TJPB")),
    "TJPE": Outra("TJPE", "Tribunal de Justiça do Estado de Pernambuco", "pendente", _pendente("TJPE")),
    "TJPI": Outra("TJPI", "Tribunal de Justiça do Estado do Piauí", "pendente", _pendente("TJPI")),
    "TJPR": Outra("TJPR", "Tribunal de Justiça do Estado do Paraná", "pendente", _pendente("TJPR")),
    "TJRJ": Outra("TJRJ", "Tribunal de Justiça do Estado do Rio de Janeiro", "pendente", _pendente("TJRJ")),
    "TJRN": Outra(
        "TJRN",
        "Tribunal de Justiça do Estado do Rio Grande do Norte",
        "bloqueada",
        "A consulta pública do TJRN recusou a leitura automática.",
    ),
    "TJRO": Outra("TJRO", "Tribunal de Justiça do Estado de Rondônia", "pendente", _pendente("TJRO")),
    "TJRR": Outra("TJRR", "Tribunal de Justiça do Estado de Roraima", "pendente", _pendente("TJRR")),
    "TJRS": Outra("TJRS", "Tribunal de Justiça do Estado do Rio Grande do Sul", "pendente", _pendente("TJRS")),
    "TJSC": Outra("TJSC", "Tribunal de Justiça do Estado de Santa Catarina", "sc"),
    "TJSE": Outra("TJSE", "Tribunal de Justiça do Estado de Sergipe", "pendente", _pendente("TJSE")),
    "TJTO": Outra("TJTO", "Tribunal de Justiça do Estado do Tocantins", "pendente", _pendente("TJTO")),
}

_ORDEM = (
    "TJSP",
    "TJAC",
    "TJAL",
    "TJAM",
    "TJAP",
    "TJBA",
    "TJCE",
    "TJDFT",
    "TJES",
    "TJGO",
    "TJMA",
    "TJMG",
    "TJMS",
    "TJMT",
    "TJPA",
    "TJPB",
    "TJPE",
    "TJPI",
    "TJPR",
    "TJRJ",
    "TJRN",
    "TJRO",
    "TJRR",
    "TJRS",
    "TJSC",
    "TJSE",
    "TJTO",
    TRT15,
)
_CODIGOS = ", ".join(_ORDEM)


def codigo_tribunal(value: str) -> str:
    """Devolve a sigla aceita. Vazio continua no TJSP."""
    code = re.sub(r"[^A-Za-z0-9]", "", value or "").upper()
    if code in {"", "TJSP"}:
        return "TJSP"
    if code in ESAJ or code == TRT15 or code in OUTRAS:
        return code
    raise KeyError(code)


def tribunais_aceitos() -> str:
    return _CODIGOS


def nome_tribunal(codigo: str) -> str:
    if codigo == TRT15:
        return "Tribunal Regional do Trabalho da 15ª Região"
    if codigo in ESAJ:
        return ESAJ[codigo].nome
    return OUTRAS[codigo].nome
