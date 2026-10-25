"""Credencial da conta e abertura da sessão."""

import hashlib
import re
import secrets

from tjsp_cjsg.casos_de_uso.apoio import epoca
from tjsp_cjsg.dominio.erros import AuthError
from tjsp_cjsg.dominio.gateway.repositorio import Store

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_MIN_PASSWORD = 8
_MAX_PASSWORD = 200
_SESSION_DAYS = 14


def email_valido(value: str) -> str:
    address = value.strip().lower()
    if not _EMAIL.match(address):
        raise AuthError("Informe um e-mail válido.")
    return address


def senha_valida(value: str) -> None:
    if len(value) < _MIN_PASSWORD:
        raise AuthError("A senha precisa ter pelo menos 8 caracteres.")
    if len(value) > _MAX_PASSWORD:
        raise AuthError("A senha passou de 200 caracteres.")


def hash_senha(password: str, salt: bytes | None = None) -> tuple[str, str]:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return salt.hex(), digest.hex()


def senha_confere(password: str, profile: dict) -> bool:
    try:
        salt = bytes.fromhex(str(profile["salt"]))
        _, digest = hash_senha(password, salt)
    except (KeyError, ValueError):
        return False
    return secrets.compare_digest(digest, str(profile.get("passwordHash", "")))


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def encerrar_sessoes(table: Store, address: str) -> None:
    for sessao in table.query_pk(f"USER#{address}", "SESSION#"):
        chave = str(sessao["sk"]).removeprefix("SESSION#")
        table.delete(f"SESSION#{chave}", "SESSION")
        table.delete(sessao["pk"], sessao["sk"])


def abrir_sessao(table: Store, address: str) -> str:
    token = secrets.token_urlsafe(32)
    chave = digest(token)
    expira = epoca() + _SESSION_DAYS * 24 * 60 * 60
    table.put(
        {
            "pk": f"SESSION#{chave}",
            "sk": "SESSION",
            "email": address,
            "ttl": expira,
        }
    )
    table.put(
        {
            "pk": f"USER#{address}",
            "sk": f"SESSION#{chave}",
            "ttl": expira,
        }
    )
    return token
