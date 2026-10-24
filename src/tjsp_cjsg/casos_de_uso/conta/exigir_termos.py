"""Recusa mensagem nova enquanto o aceite da versão vigente não existir."""

from tjsp_cjsg.dominio.entidade.termos import aceito
from tjsp_cjsg.dominio.erros import AuthError
from tjsp_cjsg.dominio.gateway.repositorio import Store


class ExigirTermos:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "ExigirTermos":
        return ExigirTermos(repositorio)

    def executar(self, email: str) -> None:
        item = self.repositorio.get(f"USER#{email}", "PROFILE")
        if not aceito(item):
            raise AuthError("Aceite os termos e a política de privacidade para continuar.", 403)
