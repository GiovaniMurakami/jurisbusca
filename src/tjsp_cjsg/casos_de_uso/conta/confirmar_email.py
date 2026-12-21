"""Confirma o e-mail e abre a sessão."""

from tjsp_cjsg.casos_de_uso.apoio import agora
from tjsp_cjsg.casos_de_uso.conta.apoio import abrir_sessao
from tjsp_cjsg.casos_de_uso.conta.link import consumir_link
from tjsp_cjsg.dominio.erros import AuthError
from tjsp_cjsg.dominio.gateway.repositorio import Store


class ConfirmarEmail:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "ConfirmarEmail":
        return ConfirmarEmail(repositorio)

    def executar(self, token: str) -> tuple[str, str]:
        address = consumir_link(self.repositorio, token, "confirmacao")
        profile = self.repositorio.get(f"USER#{address}", "PROFILE")
        if profile is None:
            raise AuthError("Este link não vale mais. Peça outro.")
        profile["emailVerificado"] = True
        profile["ultimaAtividadeEm"] = agora()
        self.repositorio.put(profile)
        return address, abrir_sessao(self.repositorio, address)
