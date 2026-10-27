"""Conta uma mensagem usada no período, na franquia de quem paga, com o dia, a pessoa e a origem."""

from tjsp_cjsg.casos_de_uso.assinatura.apoio import repositorio
from tjsp_cjsg.casos_de_uso.assinatura.consumo import registrar_consumo
from tjsp_cjsg.casos_de_uso.assinatura.titular import titular
from tjsp_cjsg.dominio.gateway.repositorio import Store


class RegistrarMensagem:
    def __init__(self, repositorio_conta: Store) -> None:
        self.repositorio = repositorio_conta

    @staticmethod
    def criar(repositorio_conta: Store) -> "RegistrarMensagem":
        return RegistrarMensagem(repositorio_conta)

    def executar(self, email: str, origem: str = "pagina") -> None:
        dono, item = titular(self.repositorio, email)
        if item is None:
            return
        item["usadas"] = int(item.get("usadas") or 0) + 1
        self.repositorio.put(item)
        registrar_consumo(self.repositorio, dono, email, item, origem)


def registrar_mensagem(email: str, store: Store | None = None, origem: str = "pagina") -> None:
    RegistrarMensagem.criar(repositorio(store)).executar(email, origem)
