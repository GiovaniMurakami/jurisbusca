"""Estado da consulta em curso, compartilhado pela função e pela montagem da resposta."""

from __future__ import annotations

from contextvars import ContextVar

from tjsp_cjsg.dominio.entidade.corte import TRTS

_consulta: ContextVar[dict] = ContextVar("consulta", default={})
_continuidade: ContextVar[bool] = ContextVar("continuidade", default=False)
_anterior_ementa: ContextVar[str] = ContextVar("anterior_ementa", default="")
_avisos: ContextVar[tuple[str, ...]] = ContextVar("avisos", default=())
_corte: ContextVar[str] = ContextVar("corte", default="")
# A conversa cujo andamento a página acompanha enquanto a consulta roda.
_andamento: ContextVar[str | None] = ContextVar("andamento", default=None)
# As decisões da última consulta, para a interface do MCP desenhar os cartões.
_estruturado: ContextVar[dict | None] = ContextVar("estruturado", default=None)

# O TJDFT publica a data do julgamento como um dia. Um intervalo não entra.
_SO_DIA = {"TJDFT"}
_JUNTADA = {"TJES", *TRTS}
