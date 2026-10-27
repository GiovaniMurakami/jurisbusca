"""A conta criada com senha provisória troca a senha antes de usar o resto da API."""

from tjsp_cjsg.dominio.erros import AuthError
from tjsp_cjsg.dominio.gateway.repositorio import Store


class ExigirSenhaNova:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "ExigirSenhaNova":
        return ExigirSenhaNova(repositorio)

    def pendente(self, email: str) -> bool:
        profile = self.repositorio.get(f"USER#{email}", "PROFILE")
        return bool(profile and profile.get("trocarSenha") is True)

    def executar(self, email: str) -> None:
        if self.pendente(email):
            raise AuthError("Troque a senha provisória para continuar.", 403)
