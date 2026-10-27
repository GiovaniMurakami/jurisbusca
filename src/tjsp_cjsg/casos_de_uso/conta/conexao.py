"""Acesso de uma IA ao MCP público. O token sai do login por OAuth; os gerados antes valem até expirar."""

import os

from tjsp_cjsg.casos_de_uso.apoio import epoca
from tjsp_cjsg.casos_de_uso.conta.apoio import digest
from tjsp_cjsg.dominio.gateway.repositorio import Store

_URL = "https://api.jurisbusca.com.br/mcp"
_URL_HOMOLOG = "https://homologapi.jurisbusca.com.br/mcp"


class IdentificarConexao:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "IdentificarConexao":
        return IdentificarConexao(repositorio)

    def executar(self, token: str) -> str | None:
        if not token:
            return None
        item = self.repositorio.get(f"CONN#{digest(token)}", "CONN")
        if item is None or int(item.get("ttl", 0)) < epoca():
            return None
        email = str(item.get("email") or "")
        if not email or self.repositorio.get(f"USER#{email}", "PROFILE") is None:
            return None
        return email


def _url_publica() -> str:
    configurada = os.environ.get("MCP_URL", "").strip().rstrip("/")
    if configurada:
        return configurada
    if "homolog" in os.environ.get("SITE_URL", ""):
        return _URL_HOMOLOG
    return _URL


def encerrar_conexao(table: Store, email: str) -> None:
    item = table.get(f"USER#{email}", "CONN")
    if item is not None:
        chave = str(item.get("chave") or "")
        if chave:
            table.delete(f"CONN#{chave}", "CONN")
        table.delete(f"USER#{email}", "CONN")
    for oauth in table.query_pk(f"USER#{email}", "OAUTH"):
        chave = str(oauth.get("chave") or "")
        refresh = str(oauth.get("refresh") or "")
        if chave:
            table.delete(f"CONN#{chave}", "CONN")
        if refresh:
            table.delete(f"RFR#{refresh}", "RFR")
        table.delete(f"USER#{email}", str(oauth.get("sk") or ""))
