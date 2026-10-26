"""Catálogo público de planos."""

from tjsp_cjsg.casos_de_uso.assinatura.apoio import reais
from tjsp_cjsg.dominio.entidade.plano import PLANOS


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
            }
            for plano in PLANOS.values()
            if plano.publicado and plano.venda
        ]


def listar_planos() -> list[dict]:
    return ListarPlanos.criar().executar()
