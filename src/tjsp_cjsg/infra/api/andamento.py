"""Etapas da consulta em curso, para a página acompanhar a espera."""

from tjsp_cjsg.casos_de_uso.consulta.contexto import _andamento
from tjsp_cjsg.composicao import casos


def registrar_etapa(texto: str, *, reiniciar: bool = False, envio: str = "") -> None:
    """Grava uma etapa para a página. Uma falha aqui não interrompe a consulta."""
    conversa = _andamento.get()
    if not conversa:
        return
    try:
        casos.registrar_andamento().executar(conversa, texto, reiniciar=reiniciar, envio=envio)
    except Exception:
        return
