"""Apaga a conversa, as mensagens e o link público."""

from tjsp_cjsg.casos_de_uso.apoio import tabela
from tjsp_cjsg.casos_de_uso.conversa.apoio import da_conta
from tjsp_cjsg.dominio.gateway.repositorio import Store


class ApagarConversa:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "ApagarConversa":
        return ApagarConversa(repositorio)

    def executar(self, email: str, conversation_id: str) -> None:
        item = da_conta(self.repositorio, email, conversation_id)
        token = str(item.get("shareToken") or "")
        if token:
            self.repositorio.delete(f"SHARE#{token}", "SHARE")
        self.repositorio.delete(f"USER#{email}", f"CONV#{conversation_id}")
        for message in self.repositorio.query_pk(f"CONV#{conversation_id}", "MSG#"):
            self.repositorio.delete(message["pk"], message["sk"])


def delete_conversation(email: str, conversation_id: str, store: Store | None = None) -> None:
    ApagarConversa.criar(tabela(store)).executar(email, conversation_id)
