"""Link de uso único para confirmar o e-mail ou trocar a senha."""

import secrets

from tjsp_cjsg.casos_de_uso.apoio import epoca
from tjsp_cjsg.casos_de_uso.conta.apoio import digest
from tjsp_cjsg.dominio.erros import AuthError
from tjsp_cjsg.dominio.gateway.repositorio import Store

_PRAZO = {"confirmacao": 24 * 60 * 60, "senha": 60 * 60}
_INVALIDO = "Este link não vale mais. Peça outro."


def gravar_link(table: Store, email: str, tipo: str) -> str:
    anterior = table.get(f"USER#{email}", f"LINK#{tipo}")
    if anterior:
        table.delete(f"LINK#{anterior['chave']}", tipo)
        table.delete(f"USER#{email}", f"LINK#{tipo}")
    token = secrets.token_urlsafe(32)
    chave = digest(token)
    expira = epoca() + _PRAZO[tipo]
    table.put({"pk": f"LINK#{chave}", "sk": tipo, "email": email, "ttl": expira})
    table.put({"pk": f"USER#{email}", "sk": f"LINK#{tipo}", "chave": chave, "ttl": expira})
    return token


def consumir_link(table: Store, token: str, tipo: str) -> str:
    bruto = token.strip()
    if not bruto or len(bruto) > 200:
        raise AuthError(_INVALIDO)
    item = table.get(f"LINK#{digest(bruto)}", tipo)
    if item is None or int(item.get("ttl") or 0) <= epoca():
        raise AuthError(_INVALIDO)
    email = str(item["email"])
    table.delete(f"LINK#{digest(bruto)}", tipo)
    table.delete(f"USER#{email}", f"LINK#{tipo}")
    return email


def apagar_link(table: Store, email: str, tipo: str) -> None:
    anterior = table.get(f"USER#{email}", f"LINK#{tipo}")
    if not anterior:
        return
    table.delete(f"LINK#{anterior['chave']}", tipo)
    table.delete(f"USER#{email}", f"LINK#{tipo}")
