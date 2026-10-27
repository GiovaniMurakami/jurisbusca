"""Busca no Stripe a assinatura da conta e grava o plano pago, mesmo com o grátis vigente."""

from tjsp_cjsg.casos_de_uso.assinatura.apoio import repositorio
from tjsp_cjsg.casos_de_uso.assinatura.resumir_assinatura import resumo
from tjsp_cjsg.casos_de_uso.assinatura.sincronizar import puxar
from tjsp_cjsg.dominio.gateway.repositorio import Store


class SincronizarAssinatura:
    """A volta do checkout chama esta ação: o grátis vigente não pede o Stripe sozinho."""

    def __init__(self, repositorio_conta: Store) -> None:
        self.repositorio = repositorio_conta

    @staticmethod
    def criar(repositorio_conta: Store) -> "SincronizarAssinatura":
        return SincronizarAssinatura(repositorio_conta)

    def executar(self, email: str) -> dict | None:
        puxar(email, self.repositorio)
        return resumo(email, self.repositorio)


def sincronizar_assinatura(email: str, store: Store | None = None) -> dict | None:
    return SincronizarAssinatura.criar(repositorio(store)).executar(email)
