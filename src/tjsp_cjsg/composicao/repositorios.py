"""Repositório usado pelos casos de uso. Os testes trocam a implementação."""

from tjsp_cjsg.dominio.gateway.repositorio import Store
from tjsp_cjsg.infra.dynamodb.repositorio import get_store


def obter() -> Store:
    return get_store()
