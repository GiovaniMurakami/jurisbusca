"""Reconhece o plano publicado a partir da assinatura do Stripe."""

import os

from tjsp_cjsg.casos_de_uso.assinatura.apoio import publicado
from tjsp_cjsg.dominio.entidade.plano import PLANOS


def plano_da_assinatura(sub: dict) -> str | None:
    metadata = sub.get("metadata") if isinstance(sub.get("metadata"), dict) else {}
    plano_id = str(metadata.get("plano") or "")
    if publicado(plano_id):
        return plano_id
    items = sub.get("items") if isinstance(sub.get("items"), dict) else {}
    data = items.get("data") if isinstance(items.get("data"), list) else []
    for item in data:
        if not isinstance(item, dict):
            continue
        price = item.get("price") if isinstance(item.get("price"), dict) else {}
        lookup = str(price.get("lookup_key") or "")
        price_id = str(price.get("id") or "")
        for plano in PLANOS.values():
            if not plano.publicado:
                continue
            esperado = os.environ.get(f"STRIPE_PRICE_{plano.id.upper()}")
            anterior = _anterior(plano.lookup_key)
            if lookup == plano.lookup_key or (anterior and lookup == anterior) or (esperado and price_id == esperado):
                return plano.id
    return None


def _anterior(lookup: str) -> str:
    if lookup == "jurisbusca_teste":
        return "assessor_teste"
    return ""
