"""Tira a conversa da lista ou devolve o fio."""

from tjsp_cjsg.casos_de_uso.apoio import agora, tabela
from tjsp_cjsg.casos_de_uso.conversa.apoio import da_conta, visao
from tjsp_cjsg.dominio.gateway.repositorio import Store


class ArquivarConversa:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "ArquivarConversa":
        return ArquivarConversa(repositorio)

    def executar(self, email: str, conversation_id: str, arquivada: bool) -> dict:
        item = da_conta(self.repositorio, email, conversation_id)
        if arquivada:
            item["archivedAt"] = agora()
        else:
            item.pop("archivedAt", None)
        self.repositorio.put(item)
        return visao(item)


def arquivar_conversa(
    email: str,
    conversation_id: str,
    arquivada: bool,
    store: Store | None = None,
) -> dict:
    return ArquivarConversa.criar(tabela(store)).executar(email, conversation_id, arquivada)
