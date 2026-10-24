"""Regras da assinatura. O catálogo é de domínio e o Stripe entra pela composição."""

from __future__ import annotations

import os
import time
from datetime import datetime, timezone

from tjsp_cjsg.dominio.entidade.plano import PLANOS, Plano
from tjsp_cjsg.dominio.erros import AuthError
from tjsp_cjsg.dominio.gateway.repositorio import Store
from tjsp_cjsg.helpers.seguranca import ORIGENS

def _tabela(store: Store | None) -> Store:
    if store is not None:
        return store
    from tjsp_cjsg.composicao.repositorios import obter

    return obter()


def _pagamento():
    from tjsp_cjsg.composicao.servicos import pagamento

    return pagamento()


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
        if plano.publicado
    ]


def resumo(email: str, store: Store | None = None) -> dict | None:
    table = _tabela(store)
    profile = _profile(table, email)
    if profile is not None and not _vigente(profile):
        _puxar(email, table)
        profile = _profile(table, email)
    if profile is None or not _vigente(profile):
        return None
    plano = PLANOS.get(str(profile.get("plano") or ""))
    franquia = profile.get("franquia")
    ilimitado = franquia == "ilimitado"
    publicado = plano is not None and plano.publicado
    return {
        "id": str(profile.get("plano") or ""),
        "nome": plano.nome if plano else str(profile.get("plano") or ""),
        "preco": _reais(plano.centavos) if publicado else "",
        "ilimitado": ilimitado,
        "mensagens": None if ilimitado else int(franquia),
        "usadas": int(profile.get("usadas") or 0),
        "ate": str(profile.get("periodoFim") or ""),
        "renova": profile.get("renova", True) is not False if publicado else False,
        "gerenciavel": publicado,
    }


def exigir_mensagem(email: str, store: Store | None = None) -> None:
    table = _tabela(store)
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
    table = _tabela(store)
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
    if not plano.publicado:
        raise ValueError("Esse plano só entra pelo perfil da conta.")
    table = _tabela(store)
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
    if plano is None or not plano.publicado:
        raise ValueError("Esse plano não existe.")
    origem = _retorno(retorno)
    table = _tabela(store)
    profile = _profile(table, email)
    if profile is None:
        raise AuthError("Entre para continuar.", 401)
    customer = str(profile.get("stripeCustomerId") or "")
    return _pagamento().checkout(email=email, plano=plano, retorno=origem, customer_id=customer)


def alterar_renovacao(email: str, manter: bool, store: Store | None = None) -> dict | None:
    table = _tabela(store)
    profile = _profile(table, email)
    if profile is None or not _vigente(profile):
        raise ValueError("Não há uma assinatura para gerenciar.")
    subscription_id = str(profile.get("stripeSubscriptionId") or "")
    if not subscription_id:
        raise ValueError("Não há uma assinatura para gerenciar.")
    sub = _pagamento().definir_renovacao(subscription_id, manter)
    metadata = dict(sub.get("metadata") or {})
    metadata.setdefault("email", email)
    metadata.setdefault("plano", str(profile.get("plano") or ""))
    _aplicar_assinatura({**sub, "metadata": metadata}, table)
    atual = resumo(email, table)
    if atual is None:
        raise ValueError("Não há uma assinatura para gerenciar.")
    return atual


def receber_evento(payload: bytes, signature: str, store: Store | None = None) -> None:
    event = _pagamento().evento(payload, signature)
    table = _tabela(store)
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


def _aplicar_sessao(session: dict, table: Store) -> None:
    if session.get("mode") != "subscription":
        return
    if session.get("payment_status") not in {"paid", "no_payment_required"}:
        return
    metadata = session.get("metadata") if isinstance(session.get("metadata"), dict) else {}
    email = str(session.get("client_reference_id") or metadata.get("email") or "")
    plano_id = str(metadata.get("plano") or "teste")
    if not email or not _publicado(plano_id):
        return
    subscription = session.get("subscription")
    if isinstance(subscription, dict):
        sub = subscription
        subscription_id = str(sub.get("id") or "")
    else:
        subscription_id = str(subscription or "")
        sub = _pagamento().assinatura(subscription_id) if subscription_id else {}
    customer = session.get("customer")
    if isinstance(customer, dict):
        customer = customer.get("id")
    _sincronizar(email, plano_id, str(customer or ""), subscription_id, sub, table)


def _aplicar_assinatura(sub: dict, table: Store) -> None:
    metadata = sub.get("metadata") if isinstance(sub.get("metadata"), dict) else {}
    email = str(metadata.get("email") or "")
    plano_id = str(metadata.get("plano") or "")
    if not email or not _publicado(plano_id):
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
    if profile is None or _concedido(profile):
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
        sub = _pagamento().buscar(email)
    except ValueError:
        return
    if sub:
        _aplicar_assinatura(sub, table)


def plano_da_assinatura(sub: dict) -> str | None:
    metadata = sub.get("metadata") if isinstance(sub.get("metadata"), dict) else {}
    plano_id = str(metadata.get("plano") or "")
    if _publicado(plano_id):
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


def _publicado(plano_id: str) -> bool:
    plano = PLANOS.get(plano_id)
    return plano is not None and plano.publicado


def _concedido(profile: dict) -> bool:
    """Plano gravado direto no perfil. O Stripe não substitui nem apaga."""
    plano = PLANOS.get(str(profile.get("plano") or ""))
    return plano is not None and not plano.publicado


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
    if origem not in ORIGENS:
        raise ValueError("Não reconheci o endereço de retorno.")
    return origem


def _reais(centavos: int) -> str:
    reais, cents = divmod(centavos, 100)
    return f"R$ {reais},{cents:02d}"

