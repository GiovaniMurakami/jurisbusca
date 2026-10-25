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


PLANOS = {
    "teste": Plano(
        id="teste",
        nome="Teste",
        centavos=100,
        mensagens=15,
        lookup_key="jurisbusca_teste",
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
