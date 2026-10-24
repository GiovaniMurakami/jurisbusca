"""Fachada da tabela. A implementação é o DynamoDB."""

from tjsp_cjsg.dominio.gateway.repositorio import Store
from tjsp_cjsg.infra.dynamodb.repositorio import DynamoStore, MemoryStore, get_store, set_store

__all__ = ["DynamoStore", "MemoryStore", "Store", "get_store", "set_store"]
