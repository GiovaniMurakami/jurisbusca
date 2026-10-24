"""Casos de uso da conta. Cada classe recebe o repositório na composição."""

from tjsp_cjsg.casos_de_uso.conta.regras import email_from_token, login, logout, signup
from tjsp_cjsg.dominio.gateway.repositorio import Store


class CadastrarConta:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "CadastrarConta":
        return CadastrarConta(repositorio)

    def executar(self, email: str, senha: str) -> str:
        return signup(email, senha, self.repositorio)


class Entrar:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "Entrar":
        return Entrar(repositorio)

    def executar(self, email: str, senha: str) -> str:
        return login(email, senha, self.repositorio)


class Sair:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "Sair":
        return Sair(repositorio)

    def executar(self, token: str) -> None:
        logout(token, self.repositorio)


class IdentificarSessao:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "IdentificarSessao":
        return IdentificarSessao(repositorio)

    def executar(self, token: str) -> str | None:
        return email_from_token(token, self.repositorio)
