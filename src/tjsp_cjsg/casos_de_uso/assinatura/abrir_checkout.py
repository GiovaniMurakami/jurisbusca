"""Abre o checkout do plano publicado."""

from tjsp_cjsg.casos_de_uso.assinatura.apoio import pagamento, profile, repositorio, retorno
from tjsp_cjsg.casos_de_uso.assinatura.desconto import cupom_primeiro_mes, elegivel_primeiro_mes
from tjsp_cjsg.dominio.entidade.plano import MAXIMO_USUARIOS, PLANOS
from tjsp_cjsg.dominio.erros import AuthError
from tjsp_cjsg.dominio.gateway.repositorio import Store


class AbrirCheckout:
    def __init__(self, repositorio_conta: Store) -> None:
        self.repositorio = repositorio_conta

    @staticmethod
    def criar(repositorio_conta: Store) -> "AbrirCheckout":
        return AbrirCheckout(repositorio_conta)

    def executar(self, email: str, plano_id: str, endereco: str, usuarios: int = 1) -> str:
        plano = PLANOS.get(plano_id)
        if plano is None or not plano.publicado or not plano.venda:
            raise ValueError("Esse plano não existe.")
        if not plano.por_usuario:
            usuarios = 1
        elif not plano.minimo_usuarios <= usuarios <= MAXIMO_USUARIOS:
            raise ValueError(f"O plano {plano.nome} vai de {plano.minimo_usuarios} a {MAXIMO_USUARIOS} usuários.")
        origem = retorno(endereco)
        item = profile(self.repositorio, email)
        if item is None:
            raise AuthError("Entre para continuar.", 401)
        customer = str(item.get("stripeCustomerId") or "")
        cupom = cupom_primeiro_mes() if elegivel_primeiro_mes(item) else None
        return pagamento().checkout(
            email=email,
            plano=plano,
            retorno=origem,
            customer_id=customer,
            quantidade=usuarios,
            cupom=cupom,
        )


def abrir_checkout(
    email: str, plano_id: str, retorno_url: str, usuarios: int = 1, store: Store | None = None
) -> str:
    return AbrirCheckout.criar(repositorio(store)).executar(email, plano_id, retorno_url, usuarios)
