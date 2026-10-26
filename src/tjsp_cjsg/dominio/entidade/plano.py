"""Catálogo de planos. O preço publicado no Stripe fica na infraestrutura."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Plano:
    id: str
    nome: str
    centavos: int
    mensagens: int | None
    lookup_key: str
    publicado: bool = True
    venda: bool = True


PLANOS = {
    "pro": Plano(
        id="pro",
        nome="Pro",
        centavos=7900,
        mensagens=300,
        lookup_key="jurisbusca_pro",
    ),
    "premium": Plano(
        id="premium",
        nome="Premium",
        centavos=14900,
        mensagens=None,
        lookup_key="jurisbusca_premium",
    ),
    "teste": Plano(
        id="teste",
        nome="Teste",
        centavos=100,
        mensagens=15,
        lookup_key="jurisbusca_teste",
        venda=False,
    ),
    "bypass": Plano(
        id="bypass",
        nome="Bypass",
        centavos=0,
        mensagens=None,
        lookup_key="",
        publicado=False,
    ),
}
