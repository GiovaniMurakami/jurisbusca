"""O que a assinatura pede do provedor de pagamento."""

from typing import Protocol

from tjsp_cjsg.dominio.entidade.plano import Plano


class Pagamento(Protocol):
    def checkout(self, *, email: str, plano: Plano, retorno: str, customer_id: str) -> str: ...

    def evento(self, payload: bytes, signature: str) -> dict: ...

    def assinatura(self, subscription_id: str) -> dict: ...

    def buscar(self, email: str) -> dict | None: ...

    def definir_renovacao(self, subscription_id: str, manter: bool) -> dict: ...
