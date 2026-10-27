"""Exige assinatura vigente antes de enviar uma mensagem. O membro de um escritório usa a franquia do escritório."""

from tjsp_cjsg.casos_de_uso.assinatura.apoio import repositorio, vigente
from tjsp_cjsg.casos_de_uso.assinatura.titular import titular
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
        _dono, item = titular(self.repositorio, email)
        if item is None or not vigente(item):
            raise AuthError("Assine um plano para enviar mensagens.", 402)
        limite = item.get("franquia")
        if limite == "ilimitado":
            return
        if int(item.get("usadas") or 0) >= int(limite):
            plano = PLANOS.get(str(item.get("plano") or ""))
            if plano is not None and plano.gratuito:
                raise AuthError(f"As {limite} mensagens grátis deste mês acabaram. Assine um plano para continuar.", 402)
            raise AuthError("As mensagens deste período acabaram.", 402)


def exigir_mensagem(email: str, store: Store | None = None) -> None:
    ExigirMensagem.criar(repositorio(store)).executar(email)
