"""Erros de negócio. A infraestrutura traduz o status para HTTP."""


class ErroDeNegocio(Exception):
    def __init__(self, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.status = status


class AuthError(ErroDeNegocio):
    pass


class SearchError(ErroDeNegocio):
    """A consulta não pôde ser feita com os filtros recebidos ou o tribunal falhou."""

    def __init__(self, message: str) -> None:
        super().__init__(message, 400)
