"""Lê uma conversa e as mensagens do fio."""

from tjsp_cjsg.casos_de_uso.apoio import tabela
from tjsp_cjsg.casos_de_uso.conversa.apoio import da_conta, mensagens, visao
from tjsp_cjsg.dominio.gateway.repositorio import Store


class BuscarConversa:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "BuscarConversa":
        return BuscarConversa(repositorio)

    def executar(self, email: str, conversation_id: str) -> dict:
        item = da_conta(self.repositorio, email, conversation_id)
        return {**visao(item), "mensagens": mensagens(self.repositorio, conversation_id)}

    def filtros(self, email: str, conversation_id: str) -> dict[str, str]:
        item = da_conta(self.repositorio, email, conversation_id)
        bruto = item.get("filtros") or {}
        if not isinstance(bruto, dict):
            return {}
        return {str(chave): str(valor) for chave, valor in bruto.items() if str(valor).strip()}

    def etapa(self, email: str, conversation_id: str) -> str:
        item = da_conta(self.repositorio, email, conversation_id)
        valor = str(item.get("etapa") or "")
        return valor if valor in {"filtro", "pesquisa"} else "filtro"


def get_conversation(email: str, conversation_id: str, store: Store | None = None) -> dict:
    return BuscarConversa.criar(tabela(store)).executar(email, conversation_id)
