"""Abre uma conversa vazia."""

import uuid

from tjsp_cjsg.casos_de_uso.apoio import agora, tabela
from tjsp_cjsg.casos_de_uso.conversa.apoio import visao
from tjsp_cjsg.dominio.gateway.repositorio import Store


class CriarConversa:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "CriarConversa":
        return CriarConversa(repositorio)

    def executar(self, email: str) -> dict:
        created = agora()
        conversation_id = str(uuid.uuid4())
        item = {
            "pk": f"USER#{email}",
            "sk": f"CONV#{conversation_id}",
            "id": conversation_id,
            "email": email,
            "title": "Nova conversa",
            "harnessSessionId": str(uuid.uuid4()),
            "createdAt": created,
            "updatedAt": created,
            "preview": "",
        }
        self.repositorio.put(item)
        return visao(item)


def create_conversation(email: str, store: Store | None = None) -> dict:
    return CriarConversa.criar(tabela(store)).executar(email)
