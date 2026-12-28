"""Quando a franquia conta: só busca real no tribunal, não esclarecimento nem filtro."""

from __future__ import annotations

# Desfechos em que a função ou a ferramenta falou com o tribunal.
STATUS_DE_BUSCA = frozenset({"ok", "vazia", "erro"})

# Interações que ajudam a montar a consulta e não gastam a franquia.
STATUS_SEM_COBRANCA = frozenset({"filtro", "conversa"})

AVISO_SEM_COBRANCA = "Esta interação não consumiu sua busca."


def eh_busca_real(busca: dict | None) -> bool:
    """Verdadeiro só quando houve consulta efetiva ao tribunal (sucesso, vazia ou erro do site)."""
    if not isinstance(busca, dict):
        return False
    status = str(busca.get("status") or "")
    if status in STATUS_DE_BUSCA:
        return True
    if status.startswith("erro"):
        return True
    return False
