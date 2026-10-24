"""Fachada da conta. A regra está nos casos de uso."""

from tjsp_cjsg.casos_de_uso.conta.regras import (
    add_exchange,
    arquivar_conversa,
    compartilhar_conversa,
    cookie_header,
    create_conversation,
    delete_conversation,
    email_from_token,
    get_conversation,
    harness_session_id,
    ler_compartilhamento,
    list_conversations,
    login,
    logout,
    rotate_harness_session,
    signup,
)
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
