"""Mantém ou cancela a renovação da assinatura."""

from tjsp_cjsg.casos_de_uso.assinatura.apoio import pagamento, profile, repositorio, vigente
from tjsp_cjsg.casos_de_uso.assinatura.resumir_assinatura import resumo
from tjsp_cjsg.casos_de_uso.assinatura.sincronizar import aplicar_assinatura
from tjsp_cjsg.dominio.gateway.repositorio import Store


class AlterarRenovacao:
    def __init__(self, repositorio_conta: Store) -> None:
        self.repositorio = repositorio_conta

    @staticmethod
    def criar(repositorio_conta: Store) -> "AlterarRenovacao":
        return AlterarRenovacao(repositorio_conta)

    def executar(self, email: str, manter: bool) -> dict | None:
        item = profile(self.repositorio, email)
        if item is None or not vigente(item):
            raise ValueError("Não há uma assinatura para gerenciar.")
        subscription_id = str(item.get("stripeSubscriptionId") or "")
        if not subscription_id:
            raise ValueError("Não há uma assinatura para gerenciar.")
        sub = pagamento().definir_renovacao(subscription_id, manter)
        metadata = dict(sub.get("metadata") or {})
        metadata.setdefault("email", email)
        metadata.setdefault("plano", str(item.get("plano") or ""))
        aplicar_assinatura({**sub, "metadata": metadata}, self.repositorio)
        atual = resumo(email, self.repositorio)
        if atual is None:
            raise ValueError("Não há uma assinatura para gerenciar.")
        return atual


def alterar_renovacao(email: str, manter: bool, store: Store | None = None) -> dict | None:
    return AlterarRenovacao.criar(repositorio(store)).executar(email, manter)
