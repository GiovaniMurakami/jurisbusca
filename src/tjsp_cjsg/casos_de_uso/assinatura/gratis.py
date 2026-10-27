"""O plano grátis: a conta sem plano pago recebe a franquia grátis todo mês, sem o Stripe."""

from datetime import date, datetime, timedelta, timezone

from tjsp_cjsg.casos_de_uso.assinatura.consumo import fim_do_periodo
from tjsp_cjsg.dominio.entidade.plano import PLANOS, franquia_de
from tjsp_cjsg.dominio.gateway.repositorio import Store

GRATIS = "gratis"


def mes_seguinte(data: datetime) -> datetime:
    ano, mes = (data.year, data.month + 1) if data.month < 12 else (data.year + 1, 1)
    seguinte = date(ano + 1, 1, 1) if mes == 12 else date(ano, mes + 1, 1)
    return data.replace(year=ano, month=mes, day=min(data.day, (seguinte - timedelta(days=1)).day))


def conceder_gratis(table: Store, item: dict) -> dict:
    """Abre o mês grátis. Quem já estava no grátis segue no mesmo dia de renovação."""
    agora = datetime.now(timezone.utc).replace(microsecond=0)
    anterior = fim_do_periodo(item) if item.get("plano") == GRATIS else None
    fim = anterior or agora
    while fim <= agora:
        fim = mes_seguinte(fim)
    item["plano"] = GRATIS
    item["franquia"] = franquia_de(PLANOS[GRATIS])
    item["usadas"] = 0
    item["periodoFim"] = fim.isoformat(timespec="seconds")
    item["renova"] = True
    for chave in ("usuarios", "stripeSubscriptionId"):
        item.pop(chave, None)
    table.put(item)
    return item
