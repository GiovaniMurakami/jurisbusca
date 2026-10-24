"""Contrato de um caso de uso: a composição monta, a rota chama executar."""

from typing import Protocol


class CasoDeUso(Protocol):
    def executar(self, *args, **kwargs): ...
