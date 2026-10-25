"""O que o caso de uso pede para enviar um e-mail. O SES implementa isto."""

from typing import Protocol


class Correio(Protocol):
    def enviar(self, destino: str, assunto: str, texto: str, html: str = "") -> None: ...
