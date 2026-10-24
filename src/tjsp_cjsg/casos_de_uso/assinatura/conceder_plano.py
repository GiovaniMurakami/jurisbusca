"""Grava o plano vigente no perfil da conta."""

from tjsp_cjsg.casos_de_uso.assinatura.apoio import franquia as franquia_do_plano, profile, repositorio
from tjsp_cjsg.dominio.entidade.plano import PLANOS
from tjsp_cjsg.dominio.gateway.repositorio import Store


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
    table = repositorio(store)
    item = profile(table, email)
    if item is None:
        return
    mesmo = item.get("periodoFim") == periodo_fim and item.get("plano") == plano_id
    item["plano"] = plano_id
    item["franquia"] = franquia_do_plano(plano) if franquia is None else franquia
    item["periodoFim"] = periodo_fim
    item["stripeCustomerId"] = customer_id
    item["stripeSubscriptionId"] = subscription_id
    item["renova"] = renova
    if not mesmo:
        item["usadas"] = 0
    table.put(item)
