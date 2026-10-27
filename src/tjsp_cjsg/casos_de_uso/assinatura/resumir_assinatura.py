"""Resumo da assinatura vigente. O membro de um escritório vê o plano do escritório, sem gerenciar."""

from tjsp_cjsg.casos_de_uso.assinatura.apoio import reais, repositorio, vigente
from tjsp_cjsg.casos_de_uso.assinatura.titular import titular
from tjsp_cjsg.dominio.entidade.plano import PLANOS
from tjsp_cjsg.dominio.gateway.repositorio import Store


class ResumirAssinatura:
    def __init__(self, repositorio_conta: Store) -> None:
        self.repositorio = repositorio_conta

    @staticmethod
    def criar(repositorio_conta: Store) -> "ResumirAssinatura":
        return ResumirAssinatura(repositorio_conta)

    def executar(self, email: str) -> dict | None:
        dono, item = titular(self.repositorio, email)
        if item is None or not vigente(item):
            return None
        plano = PLANOS.get(str(item.get("plano") or ""))
        limite = item.get("franquia")
        ilimitado = limite == "ilimitado"
        visivel = plano is not None and plano.publicado
        gratuito = plano is not None and plano.gratuito
        membro = dono != email
        usuarios = int(item.get("usuarios") or 1)
        resumo_atual = {
            "id": str(item.get("plano") or ""),
            "nome": plano.nome if plano else str(item.get("plano") or ""),
            "preco": reais(plano.centavos * (usuarios if plano.por_usuario else 1)) if visivel else "",
            "ilimitado": ilimitado,
            "mensagens": None if ilimitado else int(limite),
            "usadas": int(item.get("usadas") or 0),
            "ate": str(item.get("periodoFim") or ""),
            "renova": gratuito or (item.get("renova", True) is not False if visivel else False),
            "gerenciavel": visivel and not membro,
            "mcp": plano.mcp if plano else True,
            "peticao": plano.peticao if plano else True,
            "gratuito": gratuito,
        }
        if plano is not None and plano.por_usuario:
            resumo_atual["escritorio"] = {
                "papel": "membro" if membro else "titular",
                "titular": dono,
                "usuarios": usuarios,
            }
        return resumo_atual


def resumo(email: str, store: Store | None = None) -> dict | None:
    return ResumirAssinatura.criar(repositorio(store)).executar(email)
