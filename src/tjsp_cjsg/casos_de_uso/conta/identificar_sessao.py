"""Lê o e-mail da sessão ainda válida."""

from tjsp_cjsg.casos_de_uso.apoio import epoca, tabela
from tjsp_cjsg.casos_de_uso.conta.apoio import digest
from tjsp_cjsg.dominio.gateway.repositorio import Store


class IdentificarSessao:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "IdentificarSessao":
        return IdentificarSessao(repositorio)

    def executar(self, token: str) -> str | None:
        if not token:
            return None
        session = self.repositorio.get(f"SESSION#{digest(token)}", "SESSION")
        if session is None or int(session.get("ttl", 0)) < epoca():
            return None
        email = str(session["email"])
        if self.repositorio.get(f"USER#{email}", "PROFILE") is None:
            return None
        return email


def email_from_token(token: str, store: Store | None = None) -> str | None:
    return IdentificarSessao.criar(tabela(store)).executar(token)
