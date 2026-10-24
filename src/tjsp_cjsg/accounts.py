"""Contas, cookie de sessão e histórico de conversas."""

from __future__ import annotations

import hashlib
import re
import secrets
import time
import uuid
from datetime import datetime, timezone

from tjsp_cjsg.store import Store, get_store

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_MIN_PASSWORD = 8
_MAX_PASSWORD = 200
_SESSION_DAYS = 14
COOKIE_NAME = "tjsp_sessao"


class AuthError(Exception):
    def __init__(self, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.status = status


def signup(email: str, password: str, store: Store | None = None) -> str:
    address = _email(email)
    _password(password)
    table = store or get_store()
    salt, digest = _hash_password(password)
    created = _now()
    saved = table.put(
        {
            "pk": f"USER#{address}",
            "sk": "PROFILE",
            "email": address,
            "salt": salt,
            "passwordHash": digest,
            "createdAt": created,
        },
        if_absent=True,
    )
    if not saved:
        raise AuthError("Já existe uma conta com este e-mail.", 409)
    return _open_session(table, address)


def login(email: str, password: str, store: Store | None = None) -> str:
    address = _email(email)
    _password(password)
    table = store or get_store()
    profile = table.get(f"USER#{address}", "PROFILE")
    if profile is None or not _password_matches(password, profile):
        raise AuthError("E-mail ou senha incorretos.", 401)
    return _open_session(table, address)


def logout(token: str, store: Store | None = None) -> None:
    if not token:
        return
    (store or get_store()).delete(f"SESSION#{_digest(token)}", "SESSION")


def email_from_token(token: str, store: Store | None = None) -> str | None:
    if not token:
        return None
    table = store or get_store()
    session = table.get(f"SESSION#{_digest(token)}", "SESSION")
    if session is None or int(session.get("ttl", 0)) < _epoch():
        return None
    return str(session["email"])


def list_conversations(email: str, *, arquivadas: bool = False, store: Store | None = None) -> list[dict]:
    table = store or get_store()
    rows = table.query_pk(f"USER#{email}", "CONV#")
    chosen = [item for item in rows if bool(item.get("archivedAt")) == arquivadas]
    chosen.sort(key=lambda item: item.get("updatedAt", ""), reverse=True)
    return [_conversation_view(item) for item in chosen]


def create_conversation(email: str, store: Store | None = None) -> dict:
    table = store or get_store()
    created = _now()
    conversation_id = str(uuid.uuid4())
    item = {
        "pk": f"USER#{email}",
        "sk": f"CONV#{conversation_id}",
        "id": conversation_id,
        "email": email,
        "title": "Nova conversa",
        "harnessSessionId": str(uuid.uuid4()),
        "createdAt": created,
        "updatedAt": created,
        "preview": "",
    }
    table.put(item)
    return _conversation_view(item)


def get_conversation(email: str, conversation_id: str, store: Store | None = None) -> dict:
    table = store or get_store()
    item = _owned(table, email, conversation_id)
    return {**_conversation_view(item), "mensagens": _messages(table, conversation_id)}


def delete_conversation(email: str, conversation_id: str, store: Store | None = None) -> None:
    table = store or get_store()
    item = _owned(table, email, conversation_id)
    token = str(item.get("shareToken") or "")
    if token:
        table.delete(f"SHARE#{token}", "SHARE")
    table.delete(f"USER#{email}", f"CONV#{conversation_id}")
    for message in table.query_pk(f"CONV#{conversation_id}", "MSG#"):
        table.delete(message["pk"], message["sk"])


def arquivar_conversa(
    email: str,
    conversation_id: str,
    arquivada: bool,
    store: Store | None = None,
) -> dict:
    table = store or get_store()
    item = _owned(table, email, conversation_id)
    if arquivada:
        item["archivedAt"] = _now()
    else:
        item.pop("archivedAt", None)
    table.put(item)
    return _conversation_view(item)


def compartilhar_conversa(email: str, conversation_id: str, store: Store | None = None) -> str:
    table = store or get_store()
    item = _owned(table, email, conversation_id)
    token = str(item.get("shareToken") or "")
    if token and table.get(f"SHARE#{token}", "SHARE"):
        return token
    token = secrets.token_urlsafe(18)
    table.put(
        {
            "pk": f"SHARE#{token}",
            "sk": "SHARE",
            "email": email,
            "conversationId": conversation_id,
            "createdAt": _now(),
        }
    )
    item["shareToken"] = token
    table.put(item)
    return token


def ler_compartilhamento(token: str, store: Store | None = None) -> dict:
    table = store or get_store()
    share = table.get(f"SHARE#{token}", "SHARE")
    if share is None:
        raise AuthError("Este link não está mais disponível.", 404)
    try:
        item = _owned(table, str(share["email"]), str(share["conversationId"]))
    except AuthError as exc:
        raise AuthError("Este link não está mais disponível.", 404) from exc
    return {
        "titulo": item.get("title") or "Nova conversa",
        "mensagens": _messages(table, str(share["conversationId"])),
    }


def add_exchange(
    email: str,
    conversation_id: str,
    pergunta: str,
    resposta: str,
    *,
    anexo: bool,
    tribunal: str = "",
    store: Store | None = None,
) -> dict:
    table = store or get_store()
    item = _owned(table, email, conversation_id)
    moment = _now()
    base = time.time_ns()
    user_text = pergunta.strip() or "Arquivo anexado"
    table.put(
        {
            "pk": f"CONV#{conversation_id}",
            "sk": f"MSG#{base:020d}",
            "role": "user",
            "text": user_text,
            "anexo": anexo,
            "tribunal": tribunal,
            "createdAt": moment,
        }
    )
    table.put(
        {
            "pk": f"CONV#{conversation_id}",
            "sk": f"MSG#{base + 1:020d}",
            "role": "assistant",
            "text": resposta,
            "createdAt": moment,
        }
    )
    title = item.get("title") or "Nova conversa"
    if title == "Nova conversa" and pergunta.strip():
        title = pergunta.strip()[:80]
    item["title"] = title
    item["preview"] = resposta.strip()[:140]
    item["updatedAt"] = moment
    table.put(item)
    return {**_conversation_view(item), "mensagens": _messages(table, conversation_id)}


def harness_session_id(email: str, conversation_id: str, store: Store | None = None) -> str:
    item = _owned(store or get_store(), email, conversation_id)
    return str(item["harnessSessionId"])


def rotate_harness_session(email: str, conversation_id: str, store: Store | None = None) -> None:
    table = store or get_store()
    item = _owned(table, email, conversation_id)
    item["harnessSessionId"] = str(uuid.uuid4())
    table.put(item)


def cookie_header(token: str, *, secure: bool) -> str:
    flags = "HttpOnly; SameSite=Lax; Path=/; Max-Age=1209600"
    if secure:
        flags += "; Secure"
    return f"{COOKIE_NAME}={token}; {flags}"


def clear_cookie(*, secure: bool) -> str:
    flags = "HttpOnly; SameSite=Lax; Path=/; Max-Age=0"
    if secure:
        flags += "; Secure"
    return f"{COOKIE_NAME}=; {flags}"


def read_cookie(event: dict, name: str = COOKIE_NAME) -> str:
    header = (event.get("headers") or {}).get("cookie", "")
    pieces = [header]
    for cookie in event.get("cookies") or []:
        pieces.append(str(cookie))
    prefix = f"{name}="
    for piece in ";".join(pieces).split(";"):
        item = piece.strip()
        if item.startswith(prefix):
            return item[len(prefix) :]
    return ""


def _owned(table: Store, email: str, conversation_id: str) -> dict:
    item = table.get(f"USER#{email}", f"CONV#{conversation_id}")
    if item is None or item.get("email") != email:
        raise AuthError("Conversa não encontrada.", 404)
    return item


def _messages(table: Store, conversation_id: str) -> list[dict]:
    rows = table.query_pk(f"CONV#{conversation_id}", "MSG#")
    rows.sort(key=lambda item: item["sk"])
    messages = []
    for row in rows:
        message = {
            "papel": row["role"],
            "texto": row["text"],
            "quando": row.get("createdAt", ""),
            "anexo": bool(row.get("anexo")),
        }
        if row.get("tribunal"):
            message["tribunal"] = row["tribunal"]
        messages.append(message)
    return messages


def _conversation_view(item: dict) -> dict:
    return {
        "id": item["id"],
        "titulo": item.get("title") or "Nova conversa",
        "previa": item.get("preview") or "",
        "atualizado": item.get("updatedAt") or item.get("createdAt") or "",
        "arquivada": bool(item.get("archivedAt")),
    }


def _open_session(table: Store, email: str) -> str:
    token = secrets.token_urlsafe(32)
    table.put(
        {
            "pk": f"SESSION#{_digest(token)}",
            "sk": "SESSION",
            "email": email,
            "ttl": _epoch() + _SESSION_DAYS * 24 * 60 * 60,
        }
    )
    return token


def _email(value: str) -> str:
    address = value.strip().lower()
    if not _EMAIL.match(address):
        raise AuthError("Informe um e-mail válido.")
    return address


def _password(value: str) -> None:
    if len(value) < _MIN_PASSWORD:
        raise AuthError("A senha precisa ter pelo menos 8 caracteres.")
    if len(value) > _MAX_PASSWORD:
        raise AuthError("A senha passou de 200 caracteres.")


def _hash_password(password: str, salt: bytes | None = None) -> tuple[str, str]:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return salt.hex(), digest.hex()


def _password_matches(password: str, profile: dict) -> bool:
    try:
        salt = bytes.fromhex(str(profile["salt"]))
        _, digest = _hash_password(password, salt)
    except (KeyError, ValueError):
        return False
    return secrets.compare_digest(digest, str(profile.get("passwordHash", "")))


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def _epoch() -> int:
    return int(datetime.now(timezone.utc).timestamp())
