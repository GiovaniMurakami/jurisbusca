"""Catálogo de planos. O preço publicado no Stripe fica na infraestrutura."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Plano:
    id: str
    nome: str
    centavos: int
    mensagens: int | None
    lookup_key: str
    publicado: bool = True
    venda: bool = True
    # No plano por usuário, o preço e as mensagens são de cada usuário; a franquia é a soma.
    por_usuario: bool = False
    minimo_usuarios: int = 1
    # A conexão com uma IA (MCP) e o texto de petição anexado.
    mcp: bool = True
    peticao: bool = True
    # O plano grátis não passa pelo Stripe: vale para a conta sem plano pago e renova todo mês.
    gratuito: bool = False


PLANOS = {
    "gratis": Plano(
        id="gratis",
        nome="Grátis",
        centavos=0,
        mensagens=10,
        lookup_key="",
        publicado=False,
        venda=False,
        mcp=False,
        peticao=False,
        gratuito=True,
    ),
    "entrada": Plano(
        id="entrada",
        nome="Entrada",
        centavos=3900,
        mensagens=100,
        lookup_key="jurisbusca_entrada",
        mcp=False,
        peticao=False,
    ),
    "profissional": Plano(
        id="profissional",
        nome="Profissional",
        centavos=9900,
        mensagens=400,
        lookup_key="jurisbusca_profissional",
    ),
    "escritorio": Plano(
        id="escritorio",
        nome="Escritório",
        centavos=8900,
        mensagens=350,
        lookup_key="jurisbusca_escritorio",
        por_usuario=True,
        minimo_usuarios=3,
    ),
    "pro": Plano(
        id="pro",
        nome="Pro",
        centavos=7900,
        mensagens=300,
        lookup_key="jurisbusca_pro",
        venda=False,
    ),
    "premium": Plano(
        id="premium",
        nome="Premium",
        centavos=14900,
        mensagens=None,
        lookup_key="jurisbusca_premium",
        venda=False,
    ),
    "teste": Plano(
        id="teste",
        nome="Teste",
        centavos=100,
        mensagens=15,
        lookup_key="jurisbusca_teste",
        venda=False,
    ),
    "bypass": Plano(
        id="bypass",
        nome="Bypass",
        centavos=0,
        mensagens=None,
        lookup_key="",
        publicado=False,
    ),
}

MAXIMO_USUARIOS = 50


def franquia_de(plano: Plano, usuarios: int = 1) -> int | str:
    """Mensagens do período: no plano por usuário, a franquia de cada um vezes a quantidade."""
    if plano.mensagens is None:
        return "ilimitado"
    return plano.mensagens * (max(usuarios, 1) if plano.por_usuario else 1)
