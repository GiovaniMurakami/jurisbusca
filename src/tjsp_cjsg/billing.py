"""Planos por quantidade de mensagens e a conta Stripe do Assessor.

O catálogo mora aqui. O preço correspondente é o lookup `assessor_<id>` na
conta Stripe. A chave não fica no repositório: `STRIPE_SECRET_KEY` e
`STRIPE_WEBHOOK_SECRET` entram só no ambiente da função.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone

from tjsp_cjsg.accounts import AuthError
from tjsp_cjsg.store import Store, get_store

_TOLERANCIA = 300
_ORIGENS = {
    "https://main.d34vbamn1fgnay.amplifyapp.com",
    "https://homolog.d34vbamn1fgnay.amplifyapp.com",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:5174",
    "http://127.0.0.1:5175",
    "http://localhost:5173",
}


@dataclass(frozen=True)
class Plano:
    id: str
    nome: str
    centavos: int
    mensagens: int | None
    lookup_key: str


PLANOS = {
    "teste": Plano(
        id="teste",
        nome="Teste",
        centavos=100,
        mensagens=None,
        lookup_key="assessor_teste",
    ),
}


class Pagamento:
    def checkout(self, *, email: str, plano: Plano, retorno: str, customer_id: str) -> str:
        raise NotImplementedError

    def evento(self, payload: bytes, signature: str) -> dict:
        raise NotImplementedError

    def assinatura(self, subscription_id: str) -> dict:
        raise NotImplementedError

    def buscar(self, email: str) -> dict | None:
        return None

    def definir_renovacao(self, subscription_id: str, manter: bool) -> dict:
        raise NotImplementedError


class StripePagamento(Pagamento):
    def checkout(self, *, email: str, plano: Plano, retorno: str, customer_id: str) -> str:
        price = os.environ.get(f"STRIPE_PRICE_{plano.id.upper()}") or _price_id(plano)
        form = {
            "mode": "subscription",
            "line_items[0][price]": price,
            "line_items[0][quantity]": "1",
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
                plano_id = _plano_da_assinatura(sub)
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


_pagamento: Pagamento | None = None


def get_pagamento() -> Pagamento:
    global _pagamento
    if _pagamento is None:
        _pagamento = StripePagamento()
    return _pagamento


def set_pagamento(pagamento: Pagamento | None) -> None:
    global _pagamento
    _pagamento = pagamento


def listar_planos() -> list[dict]:
    return [
        {
            "id": plano.id,
            "nome": plano.nome,
            "centavos": plano.centavos,
            "moeda": "BRL",
            "preco": _reais(plano.centavos),
            "intervalo": "mês",
            "mensagens": plano.mensagens,
            "ilimitado": plano.mensagens is None,
        }
        for plano in PLANOS.values()
    ]


def resumo(email: str, store: Store | None = None) -> dict | None:
    table = store or get_store()
    profile = _profile(table, email)
    if profile is not None and not _vigente(profile):
        _puxar(email, table)
        profile = _profile(table, email)
    if profile is None or not _vigente(profile):
        return None
    plano = PLANOS.get(str(profile.get("plano") or ""))
    franquia = profile.get("franquia")
    ilimitado = franquia == "ilimitado"
    return {
        "id": str(profile.get("plano") or ""),
        "nome": plano.nome if plano else str(profile.get("plano") or ""),
        "preco": _reais(plano.centavos) if plano else "",
        "ilimitado": ilimitado,
        "mensagens": None if ilimitado else int(franquia),
        "usadas": int(profile.get("usadas") or 0),
        "ate": str(profile.get("periodoFim") or ""),
        "renova": profile.get("renova", True) is not False,
    }


def exigir_mensagem(email: str, store: Store | None = None) -> None:
    table = store or get_store()
    profile = _profile(table, email)
    if profile is not None and not _vigente(profile):
        _puxar(email, table)
        profile = _profile(table, email)
    if profile is None or not _vigente(profile):
        raise AuthError(
            "Assine o plano Teste para enviar mensagens. Ele custa R$ 1 por mês e não tem limite.",
            402,
        )
    franquia = profile.get("franquia")
    if franquia == "ilimitado":
        return
    if int(profile.get("usadas") or 0) >= int(franquia):
        raise AuthError("As mensagens deste período acabaram.", 402)


def registrar_mensagem(email: str, store: Store | None = None) -> None:
    table = store or get_store()
    profile = _profile(table, email)
    if profile is None:
        return
    profile["usadas"] = int(profile.get("usadas") or 0) + 1
    table.put(profile)


def conceder_plano(
    email: str,
    plano_id: str,
    *,
    customer_id: str,
    subscription_id: str,
    periodo_fim: str,
    franquia: int | str | None = None,
    renova: bool = True,
    store: Store | None = None,
) -> None:
    plano = PLANOS[plano_id]
    table = store or get_store()
    profile = _profile(table, email)
    if profile is None:
        return
    mesmo = profile.get("periodoFim") == periodo_fim and profile.get("plano") == plano_id
    profile["plano"] = plano_id
    profile["franquia"] = _franquia(plano) if franquia is None else franquia
    profile["periodoFim"] = periodo_fim
    profile["stripeCustomerId"] = customer_id
    profile["stripeSubscriptionId"] = subscription_id
    profile["renova"] = renova
    if not mesmo:
        profile["usadas"] = 0
    table.put(profile)


def abrir_checkout(email: str, plano_id: str, retorno: str, store: Store | None = None) -> str:
    plano = PLANOS.get(plano_id)
    if plano is None:
        raise ValueError("Esse plano não existe.")
    origem = _retorno(retorno)
    table = store or get_store()
    profile = _profile(table, email)
    if profile is None:
        raise AuthError("Entre para continuar.", 401)
    customer = str(profile.get("stripeCustomerId") or "")
    return get_pagamento().checkout(email=email, plano=plano, retorno=origem, customer_id=customer)


def alterar_renovacao(email: str, manter: bool, store: Store | None = None) -> dict | None:
    table = store or get_store()
    profile = _profile(table, email)
    if profile is None or not _vigente(profile):
        raise ValueError("Não há uma assinatura para gerenciar.")
    subscription_id = str(profile.get("stripeSubscriptionId") or "")
    if not subscription_id:
        raise ValueError("Não há uma assinatura para gerenciar.")
    sub = get_pagamento().definir_renovacao(subscription_id, manter)
    metadata = dict(sub.get("metadata") or {})
    metadata.setdefault("email", email)
    metadata.setdefault("plano", str(profile.get("plano") or ""))
    _aplicar_assinatura({**sub, "metadata": metadata}, table)
    atual = resumo(email, table)
    if atual is None:
        raise ValueError("Não há uma assinatura para gerenciar.")
    return atual


def receber_evento(payload: bytes, signature: str, store: Store | None = None) -> None:
    event = get_pagamento().evento(payload, signature)
    table = store or get_store()
    event_id = str(event.get("id") or "")
    if event_id and table.get(f"STRIPE#{event_id}", "EVENT") is not None:
        return
    kind = str(event.get("type") or "")
    data = event.get("data") if isinstance(event.get("data"), dict) else {}
    obj = data.get("object") if isinstance(data.get("object"), dict) else {}
    if kind == "checkout.session.completed":
        _aplicar_sessao(obj, table)
    elif kind in {"customer.subscription.updated", "customer.subscription.deleted"}:
        _aplicar_assinatura(obj, table)
    if event_id:
        table.put(
            {
                "pk": f"STRIPE#{event_id}",
                "sk": "EVENT",
                "ttl": int(time.time()) + 7 * 24 * 60 * 60,
            }
        )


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


def _aplicar_sessao(session: dict, table: Store) -> None:
    if session.get("mode") != "subscription":
        return
    if session.get("payment_status") not in {"paid", "no_payment_required"}:
        return
    metadata = session.get("metadata") if isinstance(session.get("metadata"), dict) else {}
    email = str(session.get("client_reference_id") or metadata.get("email") or "")
    plano_id = str(metadata.get("plano") or "teste")
    if not email or plano_id not in PLANOS:
        return
    subscription = session.get("subscription")
    if isinstance(subscription, dict):
        sub = subscription
        subscription_id = str(sub.get("id") or "")
    else:
        subscription_id = str(subscription or "")
        sub = get_pagamento().assinatura(subscription_id) if subscription_id else {}
    customer = session.get("customer")
    if isinstance(customer, dict):
        customer = customer.get("id")
    _sincronizar(email, plano_id, str(customer or ""), subscription_id, sub, table)


def _aplicar_assinatura(sub: dict, table: Store) -> None:
    metadata = sub.get("metadata") if isinstance(sub.get("metadata"), dict) else {}
    email = str(metadata.get("email") or "")
    plano_id = str(metadata.get("plano") or "")
    if not email or plano_id not in PLANOS:
        return
    customer = sub.get("customer")
    if isinstance(customer, dict):
        customer = customer.get("id")
    _sincronizar(email, plano_id, str(customer or ""), str(sub.get("id") or ""), sub, table)


def _sincronizar(
    email: str,
    plano_id: str,
    customer_id: str,
    subscription_id: str,
    sub: dict,
    table: Store,
) -> None:
    profile = _profile(table, email)
    if profile is None:
        return
    if customer_id:
        profile["stripeCustomerId"] = customer_id
    status = str(sub.get("status") or "")
    if status not in {"active", "trialing"}:
        for key in ("plano", "franquia", "usadas", "periodoFim", "stripeSubscriptionId", "renova"):
            profile.pop(key, None)
        table.put(profile)
        return
    conceder_plano(
        email,
        plano_id,
        customer_id=customer_id or str(profile.get("stripeCustomerId") or ""),
        subscription_id=subscription_id,
        periodo_fim=_periodo(sub),
        renova=not bool(sub.get("cancel_at_period_end")),
        store=table,
    )


def _puxar(email: str, table: Store) -> None:
    try:
        sub = get_pagamento().buscar(email)
    except ValueError:
        return
    if sub:
        _aplicar_assinatura(sub, table)


def _plano_da_assinatura(sub: dict) -> str | None:
    metadata = sub.get("metadata") if isinstance(sub.get("metadata"), dict) else {}
    plano_id = str(metadata.get("plano") or "")
    if plano_id in PLANOS:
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
            esperado = os.environ.get(f"STRIPE_PRICE_{plano.id.upper()}")
            if lookup == plano.lookup_key or (esperado and price_id == esperado):
                return plano.id
    return None


def _periodo(sub: dict) -> str:
    end = sub.get("current_period_end")
    if not end:
        items = sub.get("items") if isinstance(sub.get("items"), dict) else {}
        data = items.get("data") if isinstance(items.get("data"), list) else []
        if data and isinstance(data[0], dict):
            end = data[0].get("current_period_end")
    if not end:
        raise ValueError("A assinatura do Stripe não trouxe o fim do período.")
    return datetime.fromtimestamp(int(end), timezone.utc).isoformat(timespec="seconds")


def _profile(table: Store, email: str) -> dict | None:
    return table.get(f"USER#{email}", "PROFILE")


def _vigente(profile: dict) -> bool:
    if not profile.get("plano") or not profile.get("periodoFim"):
        return False
    try:
        fim = datetime.fromisoformat(str(profile["periodoFim"]))
    except ValueError:
        return False
    if fim.tzinfo is None:
        fim = fim.replace(tzinfo=timezone.utc)
    return fim > datetime.now(timezone.utc)


def _franquia(plano: Plano) -> int | str:
    return "ilimitado" if plano.mensagens is None else plano.mensagens


def _retorno(valor: str) -> str:
    origem = valor.strip().rstrip("/")
    if origem not in _ORIGENS:
        raise ValueError("Não reconheci o endereço de retorno.")
    return origem


def _reais(centavos: int) -> str:
    reais, cents = divmod(centavos, 100)
    return f"R$ {reais},{cents:02d}"


def _price_id(plano: Plano) -> str:
    found = _stripe(
        "GET",
        "/prices?"
        + urllib.parse.urlencode(
            {"lookup_keys[]": plano.lookup_key, "active": "true", "limit": "1"}
        ),
    )
    data = found.get("data") if isinstance(found.get("data"), list) else []
    if not data or not isinstance(data[0], dict) or not data[0].get("id"):
        raise ValueError("O plano ainda não está publicado na conta Stripe.")
    return str(data[0]["id"])


def _stripe(method: str, path: str, form: dict | None = None) -> dict:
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
        raise ValueError("Não foi possível falar com o Stripe.") from exc
    if not isinstance(body, dict):
        raise ValueError("Não foi possível falar com o Stripe.")
    return body
