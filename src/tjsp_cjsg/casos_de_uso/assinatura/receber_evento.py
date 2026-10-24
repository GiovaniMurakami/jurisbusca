"""Aplica um evento do webhook do Stripe, uma vez."""

import time

from tjsp_cjsg.casos_de_uso.assinatura.apoio import pagamento, repositorio
from tjsp_cjsg.casos_de_uso.assinatura.sincronizar import aplicar_assinatura, aplicar_sessao
from tjsp_cjsg.dominio.gateway.repositorio import Store


class ReceberEventoStripe:
    def __init__(self, repositorio_conta: Store) -> None:
        self.repositorio = repositorio_conta

    @staticmethod
    def criar(repositorio_conta: Store) -> "ReceberEventoStripe":
        return ReceberEventoStripe(repositorio_conta)

    def executar(self, payload: bytes, signature: str) -> None:
        event = pagamento().evento(payload, signature)
        event_id = str(event.get("id") or "")
        if event_id and self.repositorio.get(f"STRIPE#{event_id}", "EVENT") is not None:
            return
        kind = str(event.get("type") or "")
        data = event.get("data") if isinstance(event.get("data"), dict) else {}
        obj = data.get("object") if isinstance(data.get("object"), dict) else {}
        if kind == "checkout.session.completed":
            aplicar_sessao(obj, self.repositorio)
        elif kind in {"customer.subscription.updated", "customer.subscription.deleted"}:
            aplicar_assinatura(obj, self.repositorio)
        if event_id:
            self.repositorio.put(
                {
                    "pk": f"STRIPE#{event_id}",
                    "sk": "EVENT",
                    "ttl": int(time.time()) + 7 * 24 * 60 * 60,
                }
            )


def receber_evento(payload: bytes, signature: str, store: Store | None = None) -> None:
    ReceberEventoStripe.criar(repositorio(store)).executar(payload, signature)
