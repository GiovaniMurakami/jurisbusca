"""Informa a versão vigente e se a conta já aceitou."""

from tjsp_cjsg.dominio.entidade.termos import CONTATO, VERSAO, aceito
from tjsp_cjsg.dominio.gateway.repositorio import Store


class LerTermos:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "LerTermos":
        return LerTermos(repositorio)

    def executar(self, email: str) -> dict:
        item = self.repositorio.get(f"USER#{email}", "PROFILE")
        return {"versao": VERSAO, "aceito": aceito(item), "contato": CONTATO}

    def publico(self) -> dict:
        return {"versao": VERSAO, "contato": CONTATO}
