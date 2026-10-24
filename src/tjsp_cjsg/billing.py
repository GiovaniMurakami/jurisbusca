"""Fachada da assinatura. O catálogo é de domínio e o Stripe fica na infraestrutura."""

from tjsp_cjsg.casos_de_uso.assinatura.abrir_checkout import abrir_checkout
from tjsp_cjsg.casos_de_uso.assinatura.alterar_renovacao import alterar_renovacao
from tjsp_cjsg.casos_de_uso.assinatura.conceder_plano import conceder_plano
from tjsp_cjsg.casos_de_uso.assinatura.exigir_mensagem import exigir_mensagem
from tjsp_cjsg.casos_de_uso.assinatura.listar_planos import listar_planos
from tjsp_cjsg.casos_de_uso.assinatura.receber_evento import receber_evento
from tjsp_cjsg.casos_de_uso.assinatura.registrar_mensagem import registrar_mensagem
from tjsp_cjsg.casos_de_uso.assinatura.resumir_assinatura import resumo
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
