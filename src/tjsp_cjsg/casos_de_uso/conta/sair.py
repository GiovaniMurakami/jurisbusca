"""Encerra a sessão do cookie."""

from tjsp_cjsg.casos_de_uso.apoio import tabela
from tjsp_cjsg.casos_de_uso.conta.apoio import digest
from tjsp_cjsg.dominio.gateway.repositorio import Store


class Sair:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "Sair":
        return Sair(repositorio)

    def executar(self, token: str) -> None:
        if not token:
            return
        self.repositorio.delete(f"SESSION#{digest(token)}", "SESSION")


def logout(token: str, store: Store | None = None) -> None:
    Sair.criar(tabela(store)).executar(token)
