"""Cupom de 90% no 1º mês, só na primeira assinatura paga da conta."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request

from tjsp_cjsg.dominio.entidade.plano import PLANOS

CUPOM_PADRAO = "jurisbusca_primeiro_mes_90"
ENV_CUPOM = "STRIPE_FIRST_MONTH_90_COUPON_ID"


def elegivel_primeiro_mes(perfil: dict | None) -> bool:
    """Só quem nunca teve assinatura paga. Renovação e reassinatura ficam de fora."""
    if not isinstance(perfil, dict):
        return False
    if perfil.get("teveAssinaturaPaga"):
        return False
    if perfil.get("stripeSubscriptionId"):
        return False
    plano = PLANOS.get(str(perfil.get("plano") or ""))
    if plano is not None and not plano.gratuito and plano.id != "bypass":
        return False
    # Cliente Stripe antigo sem a marca: trata como já elegível só se nunca teve plano pago gravado.
    return True


def cupom_primeiro_mes() -> str | None:
    """Id do cupom: variável de ambiente, ou criação/reuso idempotente do cupom padrão."""
    configurado = os.environ.get(ENV_CUPOM, "").strip()
    if configurado:
        return configurado
    try:
        return _garantir_cupom()
    except ValueError:
        return None


def _garantir_cupom() -> str:
    key = os.environ.get("STRIPE_SECRET_KEY", "")
    if not key:
        raise ValueError("O pagamento ainda não está configurado.")
    existente = _stripe_get(f"/coupons/{urllib.parse.quote(CUPOM_PADRAO)}", key)
    if existente and existente.get("id") and not existente.get("deleted"):
        return str(existente["id"])
    criado = _stripe_post(
        "/coupons",
        {
            "id": CUPOM_PADRAO,
            "percent_off": "90",
            "duration": "once",
            "name": "1º mês com 90% OFF",
            "metadata[origem]": "jurisbusca",
        },
        key,
    )
    cupom = str(criado.get("id") or "")
    if not cupom:
        raise ValueError("O Stripe não devolveu o cupom.")
    return cupom


def _stripe_get(path: str, key: str) -> dict:
    request = urllib.request.Request(
        f"https://api.stripe.com/v1{path}",
        method="GET",
        headers={"Authorization": f"Bearer {key}"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            body = json.loads(response.read().decode())
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return {}
        raise ValueError("Não foi possível falar com o Stripe.") from exc
    return body if isinstance(body, dict) else {}


def _stripe_post(path: str, form: dict, key: str) -> dict:
    data = urllib.parse.urlencode(form).encode()
    request = urllib.request.Request(
        f"https://api.stripe.com/v1{path}",
        data=data,
        method="POST",
        headers={"Authorization": f"Bearer {key}"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            body = json.loads(response.read().decode())
    except urllib.error.HTTPError as exc:
        raise ValueError("Não foi possível falar com o Stripe.") from exc
    if not isinstance(body, dict):
        raise ValueError("Não foi possível falar com o Stripe.")
    return body
