"""Cliente HTTP do Stripe. A regra de qual plano vale fica no caso de uso."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

from tjsp_cjsg.dominio.entidade.plano import Plano
from tjsp_cjsg.dominio.gateway.pagamento import Pagamento

_TOLERANCIA = 300


class StripePagamento:
    def checkout(
        self, *, email: str, plano: Plano, retorno: str, customer_id: str, quantidade: int = 1
    ) -> str:
        price = os.environ.get(f"STRIPE_PRICE_{plano.id.upper()}") or _price_id(plano)
        form = {
            "mode": "subscription",
            "line_items[0][price]": price,
            "line_items[0][quantity]": str(max(quantidade, 1)),
            "success_url": f"{retorno}/app?assinatura=ok",
            "cancel_url": f"{retorno}/app?assinatura=cancelada",
            "client_reference_id": email,
            "locale": "pt-BR",
            "metadata[plano]": plano.id,
            "metadata[email]": email,
            "subscription_data[metadata][plano]": plano.id,
            "subscription_data[metadata][email]": email,
        }
        if customer_id:
            form["customer"] = customer_id
        else:
            form["customer_email"] = email
        session = _stripe("POST", "/checkout/sessions", form)
        url = str(session.get("url") or "")
        if not url:
            raise ValueError("O Stripe não devolveu o endereço do pagamento.")
        return url

    def evento(self, payload: bytes, signature: str) -> dict:
        return verificar_assinatura(payload, signature, os.environ.get("STRIPE_WEBHOOK_SECRET", ""))

    def assinatura(self, subscription_id: str) -> dict:
        return _stripe("GET", f"/subscriptions/{urllib.parse.quote(subscription_id)}")

    def buscar(self, email: str) -> dict | None:
        from tjsp_cjsg.casos_de_uso.assinatura.plano_da_assinatura import plano_da_assinatura

        found = _stripe(
            "GET",
            "/customers?" + urllib.parse.urlencode({"email": email, "limit": "1"}),
        )
        data = found.get("data") if isinstance(found.get("data"), list) else []
        if not data or not isinstance(data[0], dict):
            return None
        customer_id = str(data[0].get("id") or "")
        if not customer_id:
            return None
        for status in ("active", "trialing"):
            listed = _stripe(
                "GET",
                "/subscriptions?"
                + urllib.parse.urlencode(
                    {"customer": customer_id, "status": status, "limit": "10"}
                ),
            )
            items = listed.get("data") if isinstance(listed.get("data"), list) else []
            for sub in items:
                if not isinstance(sub, dict):
                    continue
                plano_id = plano_da_assinatura(sub)
                if plano_id is None:
                    continue
                metadata = dict(sub.get("metadata") or {})
                metadata["email"] = email
                metadata["plano"] = plano_id
                return {**sub, "customer": customer_id, "metadata": metadata}
        return None

    def definir_renovacao(self, subscription_id: str, manter: bool) -> dict:
        return _stripe(
            "POST",
            f"/subscriptions/{urllib.parse.quote(subscription_id)}",
            {"cancel_at_period_end": "false" if manter else "true"},
        )

    def alterar_quantidade(self, subscription_id: str, quantidade: int) -> dict:
        """Muda a quantidade de usuários; o Stripe cobra ou credita a diferença proporcional."""
        sub = self.assinatura(subscription_id)
        items = sub.get("items") if isinstance(sub.get("items"), dict) else {}
        data = items.get("data") if isinstance(items.get("data"), list) else []
        if not data or not isinstance(data[0], dict) or not data[0].get("id"):
            raise ValueError("A assinatura do Stripe não trouxe o item do plano.")
        return _stripe(
            "POST",
            f"/subscriptions/{urllib.parse.quote(subscription_id)}",
            {
                "items[0][id]": str(data[0]["id"]),
                "items[0][quantity]": str(quantidade),
                "proration_behavior": "create_prorations",
            },
        )

    def encerrar(self, customer_id: str) -> None:
        if not customer_id:
            return
        _stripe("DELETE", f"/customers/{urllib.parse.quote(customer_id)}", ausente_ok=True)

    def assinaturas(self, status: str) -> list[dict]:
        """Todas as assinaturas naquela situação, página por página."""
        achadas: list[dict] = []
        consulta = {"status": status, "limit": "100"}
        while True:
            pagina = _stripe("GET", "/subscriptions?" + urllib.parse.urlencode(consulta))
            dados = [item for item in pagina.get("data") or [] if isinstance(item, dict)]
            achadas.extend(dados)
            if not pagina.get("has_more") or not dados:
                return achadas
            consulta["starting_after"] = str(dados[-1].get("id") or "")


_pagamento: Pagamento | None = None


def get_pagamento() -> Pagamento:
    global _pagamento
    if _pagamento is None:
        _pagamento = StripePagamento()
    return _pagamento


def set_pagamento(pagamento: Pagamento | None) -> None:
    global _pagamento
    _pagamento = pagamento


def verificar_assinatura(payload: bytes, header: str, secret: str, *, agora: int | None = None) -> dict:
    if not secret:
        raise ValueError("O webhook do Stripe não está configurado.")
    stamps = []
    signatures = []
    for item in header.split(","):
        key, _, value = item.strip().partition("=")
        if key == "t" and value:
            stamps.append(value)
        elif key == "v1" and value:
            signatures.append(value)
    if not stamps or not signatures:
        raise ValueError("A assinatura do Stripe não confere.")
    try:
        timestamp = int(stamps[0])
    except ValueError as exc:
        raise ValueError("A assinatura do Stripe não confere.") from exc
    now = int(time.time()) if agora is None else agora
    if abs(now - timestamp) > _TOLERANCIA:
        raise ValueError("A assinatura do Stripe expirou.")
    signed = f"{stamps[0]}.".encode() + payload
    expected = hmac.new(secret.encode(), signed, hashlib.sha256).hexdigest()
    if not any(hmac.compare_digest(expected, item) for item in signatures):
        raise ValueError("A assinatura do Stripe não confere.")
    try:
        body = json.loads(payload)
    except json.JSONDecodeError as exc:
        raise ValueError("O evento do Stripe não é um JSON válido.") from exc
    if not isinstance(body, dict):
        raise ValueError("O evento do Stripe não é um JSON válido.")
    return body


def _price_id(plano: Plano) -> str:
    for chave in _chaves(plano.lookup_key):
        found = _stripe(
            "GET",
            "/prices?"
            + urllib.parse.urlencode(
                {"lookup_keys[]": chave, "active": "true", "limit": "1"}
            ),
        )
        data = found.get("data") if isinstance(found.get("data"), list) else []
        if data and isinstance(data[0], dict) and data[0].get("id"):
            return str(data[0]["id"])
    raise ValueError("O plano ainda não está publicado na conta Stripe.")


def _chaves(lookup: str) -> tuple[str, ...]:
    if lookup == "jurisbusca_teste":
        return (lookup, "assessor_teste")
    return (lookup,)


def _stripe(method: str, path: str, form: dict | None = None, *, ausente_ok: bool = False) -> dict:
    key = os.environ.get("STRIPE_SECRET_KEY", "")
    if not key:
        raise ValueError("O pagamento ainda não está configurado.")
    data = None if form is None else urllib.parse.urlencode(form).encode()
    request = urllib.request.Request(
        f"https://api.stripe.com/v1{path}",
        data=data,
        method=method,
        headers={"Authorization": f"Bearer {key}"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            body = json.loads(response.read().decode())
    except urllib.error.HTTPError as exc:
        if ausente_ok and exc.code == 404:
            return {}
        raise ValueError("Não foi possível falar com o Stripe.") from exc
    if not isinstance(body, dict):
        raise ValueError("Não foi possível falar com o Stripe.")
    return body
