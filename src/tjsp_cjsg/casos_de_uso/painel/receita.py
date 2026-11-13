"""A receita do painel, lida das assinaturas do Stripe."""

from datetime import datetime


def receita(pagamento, inicio: datetime) -> dict:
    """MRR em centavos, assinaturas ativas, cancelamentos agendados e cancelados no período."""
    try:
        ativas = pagamento.assinaturas("active")
        canceladas = pagamento.assinaturas("canceled")
    except ValueError as exc:
        return {"erro": str(exc)}
    mrr = sum(_mensal(assinatura) for assinatura in ativas)
    marco = int(inicio.timestamp())
    planos: dict[str, int] = {}
    for assinatura in ativas:
        plano = str((assinatura.get("metadata") or {}).get("plano") or "sem plano")
        planos[plano] = planos.get(plano, 0) + 1
    return {
        "mrrCentavos": mrr,
        "ativas": len(ativas),
        "cancelamentoAgendado": sum(1 for assinatura in ativas if assinatura.get("cancel_at_period_end")),
        "canceladasNoPeriodo": sum(1 for assinatura in canceladas if int(assinatura.get("canceled_at") or 0) >= marco),
        "porPlano": planos,
    }


def _mensal(assinatura: dict) -> int:
    total = 0
    for item in (assinatura.get("items") or {}).get("data") or []:
        preco = item.get("price") or {}
        valor = int(preco.get("unit_amount") or 0) * int(item.get("quantity") or 1)
        recorrencia = preco.get("recurring") or {}
        intervalo = str(recorrencia.get("interval") or "month")
        vezes = int(recorrencia.get("interval_count") or 1)
        if intervalo == "year":
            valor = valor // (12 * vezes)
        elif intervalo == "month":
            valor = valor // vezes
        total += valor
    return total
