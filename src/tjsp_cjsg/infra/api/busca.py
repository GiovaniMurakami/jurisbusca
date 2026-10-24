"""Entrada da função Lambda chamada pelo AgentCore Gateway."""

from __future__ import annotations

from dataclasses import replace

from tjsp_cjsg.dominio.entidade.ferramenta import ferramenta_por_nome, ferramentas_aceitas
from tjsp_cjsg.infra.busca.pesquisa import SearchError, SearchParams, search


def handler(event, context):
    if not isinstance(event, dict):
        return {"erro": "Pedido inválido."}
    try:
        params = SearchParams.from_mapping(event)
        codigo = _codigo_da_ferramenta(context)
        if codigo:
            params = replace(params, tribunal=codigo)
        import tjsp_cjsg.handler as entrada

        return entrada.search(params)
    except SearchError as exc:
        return {"erro": str(exc)}


def _codigo_da_ferramenta(context) -> str:
    nome = _nome_da_ferramenta(context)
    if not nome:
        return ""
    ferramenta = ferramenta_por_nome(nome)
    if ferramenta is None:
        raise SearchError(f"Ferramenta desconhecida. Use {ferramentas_aceitas()}.")
    return ferramenta.codigo


def _nome_da_ferramenta(context) -> str:
    custom = _custom(context)
    full = str(custom.get("bedrockAgentCoreToolName") or "").strip()
    if not full:
        return ""
    leaf = full.rsplit("/", 1)[-1]
    if "___" in leaf:
        leaf = leaf.split("___", 1)[1]
    return leaf


def _custom(context) -> dict:
    if context is None:
        return {}
    client = getattr(context, "client_context", None)
    if client is None and isinstance(context, dict):
        client = context.get("client_context")
    if client is None:
        return {}
    custom = client.get("custom") if isinstance(client, dict) else getattr(client, "custom", None)
    return custom if isinstance(custom, dict) else {}
