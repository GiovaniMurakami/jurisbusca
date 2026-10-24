"""Fachada da proteção da função HTTP."""

from tjsp_cjsg.helpers.seguranca import (
    JANELA,
    LIMITES,
    MAX_CORPO,
    MSG_CONSULTAS,
    MSG_REQUISICOES,
    MSG_TENTATIVAS,
    ORIGENS,
    LimiteExcedido,
    cabecalhos,
    identidades,
    origem_permitida,
    regra,
    reservar,
    sanitizar,
)

__all__ = [
    "JANELA",
    "LIMITES",
    "MAX_CORPO",
    "MSG_CONSULTAS",
    "MSG_REQUISICOES",
    "MSG_TENTATIVAS",
    "ORIGENS",
    "LimiteExcedido",
    "cabecalhos",
    "identidades",
    "origem_permitida",
    "regra",
    "reservar",
    "sanitizar",
]
