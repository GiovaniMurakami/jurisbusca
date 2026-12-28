"""Catálogo público de planos."""

from tjsp_cjsg.casos_de_uso.assinatura.apoio import reais
from tjsp_cjsg.dominio.entidade.plano import PLANOS

# Desconto de lançamento no 1º mês (percent_off 90, duration once), refletido na UI.
DESCONTO_PRIMEIRO_MES = 90


class ListarPlanos:
    @staticmethod
    def criar() -> "ListarPlanos":
        return ListarPlanos()

    def executar(self) -> list[dict]:
        return [
            {
                "id": plano.id,
                "nome": plano.nome,
                "centavos": plano.centavos,
                "moeda": "BRL",
                "preco": reais(plano.centavos),
                "intervalo": "mês",
                "mensagens": plano.mensagens,
                "ilimitado": plano.mensagens is None,
                "por_usuario": plano.por_usuario,
                "minimo_usuarios": plano.minimo_usuarios,
                "mcp": plano.mcp,
                "peticao": plano.peticao,
                "gratuito": plano.gratuito,
                **(
                    {
                        "primeiroMesCentavos": max(plano.centavos * (100 - DESCONTO_PRIMEIRO_MES) // 100, 0),
                        "primeiroMesPreco": reais(max(plano.centavos * (100 - DESCONTO_PRIMEIRO_MES) // 100, 0)),
                        "descontoPrimeiroMes": DESCONTO_PRIMEIRO_MES,
                    }
                    if not plano.gratuito
                    else {}
                ),
            }
            for plano in PLANOS.values()
            if (plano.publicado and plano.venda) or plano.gratuito
        ]


def listar_planos() -> list[dict]:
    return ListarPlanos.criar().executar()
