"""Versão vigente dos termos e da política de privacidade."""

VERSAO = "2026-10-25"
CONTATO = "giovani.murakami@outlook.com"


def aceito(item: dict | None) -> bool:
    if not item:
        return False
    return str(item.get("termosVersao") or "") == VERSAO and bool(item.get("termosAceitosEm"))
