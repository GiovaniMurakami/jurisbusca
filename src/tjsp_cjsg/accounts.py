"""Fachada da conta. A regra está nos casos de uso."""

from tjsp_cjsg.casos_de_uso.conta.cadastrar_conta import signup
from tjsp_cjsg.casos_de_uso.conta.cookie import cookie_header
from tjsp_cjsg.casos_de_uso.conta.entrar import login
from tjsp_cjsg.casos_de_uso.conta.identificar_sessao import email_from_token
from tjsp_cjsg.casos_de_uso.conta.sair import logout
from tjsp_cjsg.casos_de_uso.conversa.apagar_conversa import delete_conversation
from tjsp_cjsg.casos_de_uso.conversa.arquivar_conversa import arquivar_conversa
from tjsp_cjsg.casos_de_uso.conversa.buscar_conversa import get_conversation
from tjsp_cjsg.casos_de_uso.conversa.compartilhar_conversa import compartilhar_conversa
from tjsp_cjsg.casos_de_uso.conversa.criar_conversa import create_conversation
from tjsp_cjsg.casos_de_uso.conversa.ler_compartilhamento import ler_compartilhamento
from tjsp_cjsg.casos_de_uso.conversa.listar_conversas import list_conversations
from tjsp_cjsg.casos_de_uso.conversa.registrar_troca import add_exchange
from tjsp_cjsg.casos_de_uso.conversa.sessao_do_agente import harness_session_id
from tjsp_cjsg.casos_de_uso.conversa.trocar_sessao_do_agente import rotate_harness_session
from tjsp_cjsg.dominio.erros import AuthError

__all__ = [
    "AuthError",
    "add_exchange",
    "arquivar_conversa",
    "compartilhar_conversa",
    "cookie_header",
    "create_conversation",
    "delete_conversation",
    "email_from_token",
    "get_conversation",
    "harness_session_id",
    "ler_compartilhamento",
    "list_conversations",
    "login",
    "logout",
    "rotate_harness_session",
    "signup",
]
