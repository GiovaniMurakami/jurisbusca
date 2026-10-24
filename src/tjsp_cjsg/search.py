"""Fachada da busca. Os leitores dos tribunais ficam em infra.busca."""

from tjsp_cjsg.dominio.erros import SearchError
from tjsp_cjsg.infra.busca.pesquisa import SearchParams, build_response, search, validate

__all__ = ["SearchError", "SearchParams", "build_response", "search", "validate"]
