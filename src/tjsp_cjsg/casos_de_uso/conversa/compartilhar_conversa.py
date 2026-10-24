"""Grava o token público da conversa."""

import secrets

from tjsp_cjsg.casos_de_uso.apoio import agora, tabela
from tjsp_cjsg.casos_de_uso.conversa.apoio import da_conta
from tjsp_cjsg.dominio.gateway.repositorio import Store


class CompartilharConversa:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "CompartilharConversa":
        return CompartilharConversa(repositorio)

    def executar(self, email: str, conversation_id: str) -> str:
        item = da_conta(self.repositorio, email, conversation_id)
        token = str(item.get("shareToken") or "")
        if token and self.repositorio.get(f"SHARE#{token}", "SHARE"):
            return token
        token = secrets.token_urlsafe(18)
        self.repositorio.put(
            {
                "pk": f"SHARE#{token}",
                "sk": "SHARE",
                "email": email,
                "conversationId": conversation_id,
                "createdAt": agora(),
            }
        )
        item["shareToken"] = token
        self.repositorio.put(item)
        return token


def compartilhar_conversa(email: str, conversation_id: str, store: Store | None = None) -> str:
    return CompartilharConversa.criar(tabela(store)).executar(email, conversation_id)
