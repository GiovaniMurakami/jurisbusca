"""Serviços de fora do domínio. O caso de uso recebe o protocolo, não o Stripe."""

from tjsp_cjsg.dominio.gateway.pagamento import Pagamento


def pagamento() -> Pagamento:
    from tjsp_cjsg.infra.stripe.cliente import get_pagamento

    return get_pagamento()
