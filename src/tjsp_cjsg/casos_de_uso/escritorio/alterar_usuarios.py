"""O titular muda a quantidade de usuários. O Stripe cobra ou credita a diferença; a franquia acompanha."""

from tjsp_cjsg.casos_de_uso.assinatura.apoio import pagamento
from tjsp_cjsg.casos_de_uso.assinatura.resumir_assinatura import resumo
from tjsp_cjsg.casos_de_uso.assinatura.sincronizar import aplicar_assinatura
from tjsp_cjsg.casos_de_uso.escritorio.apoio import ocupados, perfil_do_titular
from tjsp_cjsg.dominio.entidade.plano import MAXIMO_USUARIOS, PLANOS
from tjsp_cjsg.dominio.gateway.repositorio import Store


class AlterarUsuarios:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "AlterarUsuarios":
        return AlterarUsuarios(repositorio)

    def executar(self, titular: str, usuarios: int) -> dict | None:
        perfil = perfil_do_titular(self.repositorio, titular)
        minimo = PLANOS["escritorio"].minimo_usuarios
        if not minimo <= usuarios <= MAXIMO_USUARIOS:
            raise ValueError(f"O plano Escritório vai de {minimo} a {MAXIMO_USUARIOS} usuários.")
        em_uso = ocupados(self.repositorio, titular)
        if usuarios < em_uso:
            raise ValueError(f"O escritório tem {em_uso} pessoas entre membros e convites. Tire alguém antes de reduzir.")
        subscription_id = str(perfil.get("stripeSubscriptionId") or "")
        if not subscription_id:
            raise ValueError("Não há uma assinatura para gerenciar.")
        sub = pagamento().alterar_quantidade(subscription_id, usuarios)
        metadata = dict(sub.get("metadata") or {})
        metadata.setdefault("email", titular)
        metadata.setdefault("plano", "escritorio")
        aplicar_assinatura({**sub, "metadata": metadata}, self.repositorio)
        return resumo(titular, self.repositorio)
