"""Grava o aceite da versão vigente."""

from tjsp_cjsg.casos_de_uso.apoio import agora
from tjsp_cjsg.dominio.entidade.termos import VERSAO
from tjsp_cjsg.dominio.erros import AuthError
from tjsp_cjsg.dominio.gateway.repositorio import Store


class AceitarTermos:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "AceitarTermos":
        return AceitarTermos(repositorio)

    def executar(self, email: str) -> None:
        item = self.repositorio.get(f"USER#{email}", "PROFILE")
        if item is None:
            raise AuthError("Entre para continuar.", 401)
        item["termosVersao"] = VERSAO
        item["termosAceitosEm"] = agora()
        self.repositorio.put(item)
