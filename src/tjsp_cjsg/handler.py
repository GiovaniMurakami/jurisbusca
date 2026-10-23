"""Entrada da função Lambda chamada pelo AgentCore Gateway."""

from __future__ import annotations

from tjsp_cjsg.search import SearchError, SearchParams, search


def handler(event, context):
    if not isinstance(event, dict):
        return {"erro": "Pedido inválido."}
    try:
        return search(SearchParams.from_mapping(event))
    except SearchError as exc:
        return {"erro": str(exc)}
