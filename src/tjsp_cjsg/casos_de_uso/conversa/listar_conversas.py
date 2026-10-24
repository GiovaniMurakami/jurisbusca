"""Lista as conversas da conta."""

from tjsp_cjsg.casos_de_uso.apoio import tabela
from tjsp_cjsg.casos_de_uso.conversa.apoio import visao
from tjsp_cjsg.dominio.gateway.repositorio import Store


class ListarConversas:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "ListarConversas":
        return ListarConversas(repositorio)

    def executar(self, email: str, *, arquivadas: bool = False) -> list[dict]:
        rows = self.repositorio.query_pk(f"USER#{email}", "CONV#")
        chosen = [item for item in rows if bool(item.get("archivedAt")) == arquivadas]
        chosen.sort(key=lambda item: item.get("updatedAt", ""), reverse=True)
        return [visao(item) for item in chosen]


def list_conversations(email: str, *, arquivadas: bool = False, store: Store | None = None) -> list[dict]:
    return ListarConversas.criar(tabela(store)).executar(email, arquivadas=arquivadas)
