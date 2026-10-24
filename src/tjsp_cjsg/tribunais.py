"""Tribunais cuja consulta pública usa o mesmo formulário do e-SAJ."""

from __future__ import annotations

import re
from dataclasses import dataclass

TRT15 = "TRT15"


@dataclass(frozen=True)
class Esaj:
    codigo: str
    nome: str
    base: str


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

_CODIGOS = ", ".join((*ESAJ, TRT15))


def codigo_tribunal(value: str) -> str:
    """Devolve TJSP, outro e-SAJ da lista ou TRT15. Vazio continua no TJSP."""
    code = re.sub(r"[^A-Za-z0-9]", "", value or "").upper()
    if code in {"", "TJSP"}:
        return "TJSP"
    if code in ESAJ or code == TRT15:
        return code
    raise KeyError(code)


def tribunais_aceitos() -> str:
    return _CODIGOS


def nome_tribunal(codigo: str) -> str:
    if codigo == TRT15:
        return "Tribunal Regional do Trabalho da 15ª Região"
    return ESAJ[codigo].nome
