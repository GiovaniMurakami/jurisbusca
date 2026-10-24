"""Relógio e a tabela que a composição entrega."""

from datetime import datetime, timezone

from tjsp_cjsg.dominio.gateway.repositorio import Store


def tabela(store: Store | None) -> Store:
    if store is not None:
        return store
    from tjsp_cjsg.composicao.repositorios import obter

    return obter()


def agora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def epoca() -> int:
    return int(datetime.now(timezone.utc).timestamp())
