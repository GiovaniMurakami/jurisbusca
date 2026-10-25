"""Pede o link para escolher outra senha. Não revela se a conta existe."""

from tjsp_cjsg.casos_de_uso.conta.apoio import email_valido
from tjsp_cjsg.casos_de_uso.conta.link import gravar_link
from tjsp_cjsg.casos_de_uso.conta.mensagem import html_senha, pagina, texto_senha
from tjsp_cjsg.dominio.gateway.correio import Correio
from tjsp_cjsg.dominio.gateway.repositorio import Store


class PedirRedefinicao:
    def __init__(self, repositorio: Store, correio: Correio) -> None:
        self.repositorio = repositorio
        self.correio = correio

    @staticmethod
    def criar(repositorio: Store, correio: Correio | None = None) -> "PedirRedefinicao":
        from tjsp_cjsg.infra.ses.correio import obter

        return PedirRedefinicao(repositorio, correio or obter())

    def executar(self, email: str) -> None:
        address = email_valido(email)
        if self.repositorio.get(f"USER#{address}", "PROFILE") is None:
            return
        link = pagina("/redefinir", gravar_link(self.repositorio, address, "senha"))
        self.correio.enviar(
            address,
            "Senha nova no JurisBusca",
            texto_senha(link),
            html_senha(link),
        )
