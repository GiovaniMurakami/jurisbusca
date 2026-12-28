"""Rota pública da busca sem login, até 10 pesquisas por dia."""

from __future__ import annotations

from tjsp_cjsg.casos_de_uso.consulta.busca_anonima import buscar_anonima
from tjsp_cjsg.composicao.repositorios import obter
from tjsp_cjsg.helpers.seguranca import _ip
from tjsp_cjsg.infra.api.http import MAX_PERGUNTA, responder, tribunal_informado


def atender_busca_anonima(event: dict, body: dict) -> dict:
    pergunta = str(body.get("pergunta") or "").strip()
    if not pergunta:
        raise ValueError("Escreva o tema da pesquisa.")
    if len(pergunta) > MAX_PERGUNTA:
        raise ValueError("A pergunta passou de 2000 caracteres.")
    tribunal = tribunal_informado(body.get("tribunal")) if str(body.get("tribunal") or "").strip() else ""
    sessao = str(body.get("sessao") or "").strip()[:80]
    resultado = buscar_anonima(
        pergunta,
        tribunal=tribunal,
        ip=_ip(event),
        sessao=sessao,
        store=obter(),
    )
    return responder(200, resultado)
