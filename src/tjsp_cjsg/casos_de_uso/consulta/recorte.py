"""Aplica o recorte que o compositor já separou da frase."""

from __future__ import annotations

_CAMPOS = ("ementa", "livre", "processo", "classe", "inicio", "fim")
_MARCAS = ("confirmar", "repetir", "sem_periodo", "qualquer_classe")
_TEXTOS = ("inicio", "fim", "ementa", "classe", "acrescentar")


def recorte_informado(valor: object) -> dict | None:
    """Aceita só o recorte conhecido. O resto da frase continua com a leitura."""
    if not isinstance(valor, dict) or not valor:
        return None
    pedido: dict = {}
    for chave in _MARCAS:
        if valor.get(chave) is True:
            pedido[chave] = True
    for chave in _TEXTOS:
        if chave not in valor:
            continue
        texto = str(valor.get(chave) or "").strip()
        if texto:
            pedido[chave] = texto[:500]
    if "pagina" in valor and not isinstance(valor.get("pagina"), bool):
        try:
            numero = int(valor.get("pagina"))
        except (TypeError, ValueError):
            numero = 0
        if 1 <= numero <= 3:
            pedido["pagina"] = str(numero)
    return pedido or None


def aplicar_recorte(pedido: dict, filtros: dict[str, str]) -> dict[str, str]:
    """Parte dos filtros gravados e muda só o que o botão trouxe."""
    base = {chave: filtros.get(chave, "") for chave in _CAMPOS}
    if filtros.get("excluir_classe"):
        base["excluir_classe"] = filtros["excluir_classe"]
        base["classe"] = ""
    if pedido.get("sem_periodo"):
        base["inicio"] = ""
        base["fim"] = ""
        base["sem_data"] = "1"
    if pedido.get("qualquer_classe"):
        base["classe"] = ""
        base.pop("excluir_classe", None)
    if pedido.get("classe"):
        base["classe"] = pedido["classe"]
        base.pop("excluir_classe", None)
    if pedido.get("inicio") and pedido.get("fim"):
        base["inicio"] = pedido["inicio"]
        base["fim"] = pedido["fim"]
        base.pop("sem_data", None)
    if pedido.get("ementa"):
        base["ementa"] = pedido["ementa"]
    elif pedido.get("acrescentar"):
        anterior = base.get("ementa", "")
        base["ementa"] = f"{anterior} {pedido['acrescentar']}".strip()
    if pedido.get("pagina"):
        base["pagina"] = pedido["pagina"]
    return base
