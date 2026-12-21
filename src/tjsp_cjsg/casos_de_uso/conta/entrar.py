"""Entrada na conta já cadastrada."""

from tjsp_cjsg.casos_de_uso.apoio import agora, tabela
from tjsp_cjsg.casos_de_uso.conta.apoio import abrir_sessao, email_valido, senha_confere, senha_valida
from tjsp_cjsg.dominio.erros import AuthError
from tjsp_cjsg.dominio.gateway.repositorio import Store


class Entrar:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "Entrar":
        return Entrar(repositorio)

    def executar(self, email: str, senha: str) -> str:
        address = email_valido(email)
        senha_valida(senha)
        profile = self.repositorio.get(f"USER#{address}", "PROFILE")
        if profile is None or not senha_confere(senha, profile):
            raise AuthError("E-mail ou senha incorretos.", 401)
        if profile.get("emailVerificado") is False:
            raise AuthError("Confirme o e-mail antes de entrar.", 403)
        profile["ultimaAtividadeEm"] = agora()
        self.repositorio.put(profile)
        return abrir_sessao(self.repositorio, address)


def login(email: str, password: str, store: Store | None = None) -> str:
    return Entrar.criar(tabela(store)).executar(email, password)
