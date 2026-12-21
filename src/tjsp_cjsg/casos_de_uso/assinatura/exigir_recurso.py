"""Confere se o plano de quem paga inclui a conexão com IA ou a petição anexada."""

from tjsp_cjsg.casos_de_uso.assinatura.titular import plano_vigente
from tjsp_cjsg.dominio.erros import AuthError
from tjsp_cjsg.dominio.gateway.repositorio import Store

_MENSAGENS = {
    "mcp": "O plano {nome} não inclui a conexão com uma IA. O Entrada, o Profissional e o Escritório incluem.",
    "peticao": "O plano {nome} não inclui anexar petição. O Profissional e o Escritório incluem.",
}


class ExigirRecurso:
    def __init__(self, repositorio_conta: Store) -> None:
        self.repositorio = repositorio_conta

    @staticmethod
    def criar(repositorio_conta: Store) -> "ExigirRecurso":
        return ExigirRecurso(repositorio_conta)

    def executar(self, email: str, recurso: str) -> None:
        plano = plano_vigente(self.repositorio, email)
        if plano is None or getattr(plano, recurso):
            return
        raise AuthError(_MENSAGENS[recurso].format(nome=plano.nome), 402)
