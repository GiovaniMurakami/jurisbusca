"""Troca a memória do agente quando a consulta fica longa demais."""

import uuid

from tjsp_cjsg.casos_de_uso.apoio import tabela
from tjsp_cjsg.casos_de_uso.conversa.apoio import da_conta
from tjsp_cjsg.dominio.gateway.repositorio import Store


class TrocarSessaoDoAgente:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "TrocarSessaoDoAgente":
        return TrocarSessaoDoAgente(repositorio)

    def executar(self, email: str, conversation_id: str) -> None:
        item = da_conta(self.repositorio, email, conversation_id)
        item["harnessSessionId"] = str(uuid.uuid4())
        self.repositorio.put(item)


def rotate_harness_session(email: str, conversation_id: str, store: Store | None = None) -> None:
    TrocarSessaoDoAgente.criar(tabela(store)).executar(email, conversation_id)
