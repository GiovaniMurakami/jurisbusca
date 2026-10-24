"""Resumo da assinatura vigente."""

from tjsp_cjsg.casos_de_uso.assinatura.apoio import profile, reais, repositorio, vigente
from tjsp_cjsg.casos_de_uso.assinatura.sincronizar import puxar
from tjsp_cjsg.dominio.entidade.plano import PLANOS
from tjsp_cjsg.dominio.gateway.repositorio import Store


class ResumirAssinatura:
    def __init__(self, repositorio_conta: Store) -> None:
        self.repositorio = repositorio_conta

    @staticmethod
    def criar(repositorio_conta: Store) -> "ResumirAssinatura":
        return ResumirAssinatura(repositorio_conta)

    def executar(self, email: str) -> dict | None:
        item = profile(self.repositorio, email)
        if item is not None and not vigente(item):
            puxar(email, self.repositorio)
            item = profile(self.repositorio, email)
        if item is None or not vigente(item):
            return None
        plano = PLANOS.get(str(item.get("plano") or ""))
        limite = item.get("franquia")
        ilimitado = limite == "ilimitado"
        visivel = plano is not None and plano.publicado
        return {
            "id": str(item.get("plano") or ""),
            "nome": plano.nome if plano else str(item.get("plano") or ""),
            "preco": reais(plano.centavos) if visivel else "",
            "ilimitado": ilimitado,
            "mensagens": None if ilimitado else int(limite),
            "usadas": int(item.get("usadas") or 0),
            "ate": str(item.get("periodoFim") or ""),
            "renova": item.get("renova", True) is not False if visivel else False,
            "gerenciavel": visivel,
        }


def resumo(email: str, store: Store | None = None) -> dict | None:
    return ResumirAssinatura.criar(repositorio(store)).executar(email)
