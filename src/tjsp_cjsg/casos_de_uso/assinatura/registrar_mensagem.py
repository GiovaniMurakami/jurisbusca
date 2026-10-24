"""Conta uma mensagem usada no período."""

from tjsp_cjsg.casos_de_uso.assinatura.apoio import profile, repositorio
from tjsp_cjsg.dominio.gateway.repositorio import Store


class RegistrarMensagem:
    def __init__(self, repositorio_conta: Store) -> None:
        self.repositorio = repositorio_conta

    @staticmethod
    def criar(repositorio_conta: Store) -> "RegistrarMensagem":
        return RegistrarMensagem(repositorio_conta)

    def executar(self, email: str) -> None:
        item = profile(self.repositorio, email)
        if item is None:
            return
        item["usadas"] = int(item.get("usadas") or 0) + 1
        self.repositorio.put(item)


def registrar_mensagem(email: str, store: Store | None = None) -> None:
    RegistrarMensagem.criar(repositorio(store)).executar(email)
