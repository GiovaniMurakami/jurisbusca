"""Conversa que pertence à conta e as mensagens do fio."""

from tjsp_cjsg.dominio.erros import AuthError
from tjsp_cjsg.dominio.gateway.repositorio import Store


def da_conta(table: Store, email: str, conversation_id: str) -> dict:
    item = table.get(f"USER#{email}", f"CONV#{conversation_id}")
    if item is None or item.get("email") != email:
        raise AuthError("Conversa não encontrada.", 404)
    return item


def mensagens(table: Store, conversation_id: str) -> list[dict]:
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


def visao(item: dict) -> dict:
    return {
        "id": item["id"],
        "titulo": item.get("title") or "Nova conversa",
        "previa": item.get("preview") or "",
        "atualizado": item.get("updatedAt") or item.get("createdAt") or "",
        "arquivada": bool(item.get("archivedAt")),
    }
