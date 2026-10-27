"""Entrada da função de chat. A rota fica em infra.api e os casos de uso na composição."""

from tjsp_cjsg.casos_de_uso.consulta.contexto import anotar_filtros
from tjsp_cjsg.casos_de_uso.consulta.resposta import incluir_ementas
from tjsp_cjsg.infra.api.agente import com_tribunal, erro_publico, mensagem, perguntar
from tjsp_cjsg.infra.api.chat import handler
from tjsp_cjsg.infra.api.http import parse_body, tribunal_informado

__all__ = [
    "anotar_filtros",
    "com_tribunal",
    "erro_publico",
    "handler",
    "incluir_ementas",
    "mensagem",
    "parse_body",
    "perguntar",
    "tribunal_informado",
]
