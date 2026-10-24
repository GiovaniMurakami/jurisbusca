"""Memória do agente nesta conversa."""

from tjsp_cjsg.casos_de_uso.apoio import tabela
from tjsp_cjsg.casos_de_uso.conversa.apoio import da_conta
from tjsp_cjsg.dominio.gateway.repositorio import Store


class SessaoDoAgente:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "SessaoDoAgente":
        return SessaoDoAgente(repositorio)

    def executar(self, email: str, conversation_id: str) -> str:
        item = da_conta(self.repositorio, email, conversation_id)
        return str(item["harnessSessionId"])


def harness_session_id(email: str, conversation_id: str, store: Store | None = None) -> str:
    return SessaoDoAgente.criar(tabela(store)).executar(email, conversation_id)
