"""Exige assinatura vigente antes de enviar uma mensagem."""

from tjsp_cjsg.casos_de_uso.assinatura.apoio import profile, repositorio, vigente
from tjsp_cjsg.casos_de_uso.assinatura.sincronizar import puxar
from tjsp_cjsg.dominio.entidade.plano import PLANOS
from tjsp_cjsg.dominio.erros import AuthError
from tjsp_cjsg.dominio.gateway.repositorio import Store


class ExigirMensagem:
    def __init__(self, repositorio_conta: Store) -> None:
        self.repositorio = repositorio_conta

    @staticmethod
    def criar(repositorio_conta: Store) -> "ExigirMensagem":
        return ExigirMensagem(repositorio_conta)

    def executar(self, email: str) -> None:
        item = profile(self.repositorio, email)
        if item is not None and not vigente(item):
            puxar(email, self.repositorio)
            item = profile(self.repositorio, email)
        if item is None or not vigente(item):
            plano = PLANOS["teste"]
            raise AuthError(
                f"Assine o plano {plano.nome} para enviar mensagens. Ele custa R$ 1 por mês e inclui {plano.mensagens} mensagens.",
                402,
            )
        limite = item.get("franquia")
        if limite == "ilimitado":
            return
        if int(item.get("usadas") or 0) >= int(limite):
            raise AuthError("As mensagens deste período acabaram.", 402)


def exigir_mensagem(email: str, store: Store | None = None) -> None:
    ExigirMensagem.criar(repositorio(store)).executar(email)
