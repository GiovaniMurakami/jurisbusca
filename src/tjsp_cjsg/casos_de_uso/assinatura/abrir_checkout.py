"""Abre o checkout do plano publicado."""

from tjsp_cjsg.casos_de_uso.assinatura.apoio import pagamento, profile, repositorio, retorno
from tjsp_cjsg.dominio.entidade.plano import PLANOS
from tjsp_cjsg.dominio.erros import AuthError
from tjsp_cjsg.dominio.gateway.repositorio import Store


class AbrirCheckout:
    def __init__(self, repositorio_conta: Store) -> None:
        self.repositorio = repositorio_conta

    @staticmethod
    def criar(repositorio_conta: Store) -> "AbrirCheckout":
        return AbrirCheckout(repositorio_conta)

    def executar(self, email: str, plano_id: str, endereco: str) -> str:
        plano = PLANOS.get(plano_id)
        if plano is None or not plano.publicado or not plano.venda:
            raise ValueError("Esse plano não existe.")
        origem = retorno(endereco)
        item = profile(self.repositorio, email)
        if item is None:
            raise AuthError("Entre para continuar.", 401)
        customer = str(item.get("stripeCustomerId") or "")
        return pagamento().checkout(email=email, plano=plano, retorno=origem, customer_id=customer)


def abrir_checkout(email: str, plano_id: str, retorno_url: str, store: Store | None = None) -> str:
    return AbrirCheckout.criar(repositorio(store)).executar(email, plano_id, retorno_url)
