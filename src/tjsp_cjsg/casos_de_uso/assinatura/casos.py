"""Casos de uso da assinatura. O Stripe entra pela composição, não por esta classe."""

from tjsp_cjsg.casos_de_uso.assinatura.gestao import (
    abrir_checkout,
    alterar_renovacao,
    exigir_mensagem,
    listar_planos,
    receber_evento,
    registrar_mensagem,
    resumo,
)
from tjsp_cjsg.dominio.gateway.repositorio import Store


class ListarPlanos:
    @staticmethod
    def criar() -> "ListarPlanos":
        return ListarPlanos()

    def executar(self) -> list[dict]:
        return listar_planos()


class ResumirAssinatura:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "ResumirAssinatura":
        return ResumirAssinatura(repositorio)

    def executar(self, email: str) -> dict | None:
        return resumo(email, self.repositorio)


class ExigirMensagem:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "ExigirMensagem":
        return ExigirMensagem(repositorio)

    def executar(self, email: str) -> None:
        exigir_mensagem(email, self.repositorio)


class RegistrarMensagem:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "RegistrarMensagem":
        return RegistrarMensagem(repositorio)

    def executar(self, email: str) -> None:
        registrar_mensagem(email, self.repositorio)


class AbrirCheckout:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "AbrirCheckout":
        return AbrirCheckout(repositorio)

    def executar(self, email: str, plano_id: str, retorno: str) -> str:
        return abrir_checkout(email, plano_id, retorno, self.repositorio)


class AlterarRenovacao:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "AlterarRenovacao":
        return AlterarRenovacao(repositorio)

    def executar(self, email: str, manter: bool) -> dict | None:
        return alterar_renovacao(email, manter, self.repositorio)


class ReceberEventoStripe:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "ReceberEventoStripe":
        return ReceberEventoStripe(repositorio)

    def executar(self, payload: bytes, signature: str) -> None:
        receber_evento(payload, signature, self.repositorio)
