"""Fachada da assinatura. O catálogo é de domínio e o Stripe fica na infraestrutura."""

from tjsp_cjsg.casos_de_uso.assinatura.gestao import (
    abrir_checkout,
    alterar_renovacao,
    conceder_plano,
    exigir_mensagem,
    listar_planos,
    receber_evento,
    registrar_mensagem,
    resumo,
)
from tjsp_cjsg.dominio.entidade.plano import PLANOS, Plano
from tjsp_cjsg.dominio.gateway.pagamento import Pagamento
from tjsp_cjsg.infra.stripe.cliente import (
    StripePagamento,
    get_pagamento,
    set_pagamento,
    verificar_assinatura,
)

__all__ = [
    "PLANOS",
    "Pagamento",
    "Plano",
    "StripePagamento",
    "abrir_checkout",
    "alterar_renovacao",
    "conceder_plano",
    "exigir_mensagem",
    "get_pagamento",
    "listar_planos",
    "receber_evento",
    "registrar_mensagem",
    "resumo",
    "set_pagamento",
    "verificar_assinatura",
]
