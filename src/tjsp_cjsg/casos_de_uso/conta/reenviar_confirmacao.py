"""Manda outro link quando a conta ainda não foi confirmada."""

from tjsp_cjsg.casos_de_uso.conta.apoio import email_valido
from tjsp_cjsg.casos_de_uso.conta.link import gravar_link
from tjsp_cjsg.casos_de_uso.conta.mensagem import html_confirmacao, pagina, texto_confirmacao
from tjsp_cjsg.dominio.gateway.correio import Correio
from tjsp_cjsg.dominio.gateway.repositorio import Store


class ReenviarConfirmacao:
    def __init__(self, repositorio: Store, correio: Correio) -> None:
        self.repositorio = repositorio
        self.correio = correio

    @staticmethod
    def criar(repositorio: Store, correio: Correio | None = None) -> "ReenviarConfirmacao":
        from tjsp_cjsg.infra.ses.correio import obter

        return ReenviarConfirmacao(repositorio, correio or obter())

    def executar(self, email: str) -> None:
        address = email_valido(email)
        profile = self.repositorio.get(f"USER#{address}", "PROFILE")
        if profile is None or profile.get("emailVerificado") is not False:
            return
        link = pagina("/confirmar", gravar_link(self.repositorio, address, "confirmacao"))
        self.correio.enviar(
            address,
            "Confirme sua conta no JurisBusca",
            texto_confirmacao(link),
            html_confirmacao(link),
        )
