"""Entrada da função de busca. A leitura dos sites fica em infra.busca."""

from tjsp_cjsg.infra.api.busca import handler
from tjsp_cjsg.infra.busca.pesquisa import search

__all__ = ["handler", "search"]
