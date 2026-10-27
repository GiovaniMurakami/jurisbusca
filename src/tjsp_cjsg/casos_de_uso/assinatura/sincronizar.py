"""Aplica no perfil o que o Stripe confirmou."""

from tjsp_cjsg.casos_de_uso.assinatura.apoio import (
    concedido,
    pagamento,
    periodo,
    profile,
    publicado,
    usuarios_da_assinatura,
)
from tjsp_cjsg.casos_de_uso.assinatura.conceder_plano import conceder_plano
from tjsp_cjsg.dominio.entidade.plano import PLANOS
from tjsp_cjsg.dominio.gateway.repositorio import Store


def aplicar_sessao(session: dict, table: Store) -> None:
    if session.get("mode") != "subscription":
        return
    if session.get("payment_status") not in {"paid", "no_payment_required"}:
        return
    metadata = session.get("metadata") if isinstance(session.get("metadata"), dict) else {}
    email = str(session.get("client_reference_id") or metadata.get("email") or "")
    plano_id = str(metadata.get("plano") or "teste")
    if not email or not publicado(plano_id):
        return
    subscription = session.get("subscription")
    if isinstance(subscription, dict):
        sub = subscription
        subscription_id = str(sub.get("id") or "")
    else:
        subscription_id = str(subscription or "")
        sub = pagamento().assinatura(subscription_id) if subscription_id else {}
    customer = session.get("customer")
    if isinstance(customer, dict):
        customer = customer.get("id")
    gravar(email, plano_id, str(customer or ""), subscription_id, sub, table)


def aplicar_assinatura(sub: dict, table: Store) -> None:
    metadata = sub.get("metadata") if isinstance(sub.get("metadata"), dict) else {}
    email = str(metadata.get("email") or "")
    plano_id = str(metadata.get("plano") or "")
    if not email or not publicado(plano_id):
        return
    customer = sub.get("customer")
    if isinstance(customer, dict):
        customer = customer.get("id")
    gravar(email, plano_id, str(customer or ""), str(sub.get("id") or ""), sub, table)


def gravar(
    email: str,
    plano_id: str,
    customer_id: str,
    subscription_id: str,
    sub: dict,
    table: Store,
) -> None:
    item = profile(table, email)
    if item is None or concedido(item):
        return
    if customer_id:
        item["stripeCustomerId"] = customer_id
    status = str(sub.get("status") or "")
    if status not in {"active", "trialing"}:
        atual = PLANOS.get(str(item.get("plano") or ""))
        if atual is not None and atual.gratuito:
            table.put(item)
            return
        for key in ("plano", "franquia", "usadas", "periodoFim", "stripeSubscriptionId", "renova", "usuarios"):
            item.pop(key, None)
        table.put(item)
        return
    conceder_plano(
        email,
        plano_id,
        customer_id=customer_id or str(item.get("stripeCustomerId") or ""),
        subscription_id=subscription_id,
        periodo_fim=periodo(sub),
        renova=not bool(sub.get("cancel_at_period_end")),
        usuarios=usuarios_da_assinatura(sub),
        store=table,
    )


def puxar(email: str, table: Store) -> None:
    try:
        sub = pagamento().buscar(email)
    except ValueError:
        return
    if sub:
        aplicar_assinatura(sub, table)
