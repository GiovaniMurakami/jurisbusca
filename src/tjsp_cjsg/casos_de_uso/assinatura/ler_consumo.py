"""O consumo do período para o painel: franquia, dias, origens, o ritmo e, no escritório, as pessoas."""

import math
from datetime import timedelta

from tjsp_cjsg.casos_de_uso.assinatura.apoio import vigente
from tjsp_cjsg.casos_de_uso.assinatura.consumo import BRASILIA, chave, fim_do_periodo, hoje, inicio_do_periodo
from tjsp_cjsg.casos_de_uso.assinatura.titular import titular
from tjsp_cjsg.dominio.entidade.plano import PLANOS
from tjsp_cjsg.dominio.gateway.repositorio import Store

DIAS_PARA_O_RITMO = 3
JANELA = 30


class LerConsumo:
    def __init__(self, repositorio_conta: Store) -> None:
        self.repositorio = repositorio_conta

    @staticmethod
    def criar(repositorio_conta: Store) -> "LerConsumo":
        return LerConsumo(repositorio_conta)

    def executar(self, email: str) -> dict | None:
        dono, perfil = titular(self.repositorio, email)
        fim = fim_do_periodo(perfil or {})
        if perfil is None or fim is None or not vigente(perfil):
            return None
        item = self.repositorio.get(f"USER#{dono}", chave(perfil)) or {}
        dias = {str(dia): int(total) for dia, total in dict(item.get("dias") or {}).items()}
        pessoas = {str(quem): int(total) for quem, total in dict(item.get("pessoas") or {}).items()}
        origens = dict(item.get("origens") or {})
        limite = perfil.get("franquia")
        ilimitado = limite == "ilimitado"
        usadas = int(perfil.get("usadas") or 0)
        inicio = inicio_do_periodo(fim)
        mensal = inicio <= hoje()
        if not mensal:
            inicio = hoje() - timedelta(days=JANELA - 1)
        termino = fim.astimezone(BRASILIA).date()
        atual = max(min(hoje(), termino), inicio)
        decorridos = (atual - inicio).days + 1
        consumo = {
            "inicio": inicio.isoformat(),
            "mensal": mensal,
            "fim": str(perfil.get("periodoFim") or ""),
            "usadas": usadas,
            "mensagens": None if ilimitado else int(limite),
            "ilimitado": ilimitado,
            "detalhadas": sum(dias.values()),
            "dias": [
                {"dia": (inicio + timedelta(days=n)).isoformat(), "total": dias.get((inicio + timedelta(days=n)).isoformat(), 0)}
                for n in range(decorridos)
            ],
            "origens": {"pagina": int(origens.get("pagina") or 0), "ia": int(origens.get("ia") or 0)},
            "ritmo": _ritmo(usadas, None if ilimitado else int(limite), inicio, decorridos, (termino - inicio).days or 1) if mensal else None,
        }
        plano = PLANOS.get(str(perfil.get("plano") or ""))
        if plano is not None and plano.por_usuario:
            consumo["escritorio"] = self._escritorio(dono, email, pessoas)
        return consumo

    def _escritorio(self, dono: str, email: str, pessoas: dict[str, int]) -> dict:
        if dono != email:
            return {"papel": "membro", "voce": pessoas.get(email, 0)}
        equipe = [dono, *sorted(str(item["email"]) for item in self.repositorio.query_pk(f"USER#{dono}", "MEMBRO#"))]
        return {
            "papel": "titular",
            "pessoas": [{"email": quem, "total": pessoas.get(quem, 0), "titular": quem == dono} for quem in equipe],
            "fora": sum(total for quem, total in pessoas.items() if quem not in equipe),
        }


def _ritmo(usadas: int, limite: int | None, inicio, decorridos: int, duracao: int) -> dict | None:
    """A média por dia e onde ela leva até a renovação. Com poucos dias, a média ainda não diz nada."""
    if usadas == 0 or decorridos < DIAS_PARA_O_RITMO:
        return None
    media = usadas / decorridos
    ritmo = {"porDia": round(media, 1), "previstas": round(media * duracao)}
    if limite is not None and usadas < limite and ritmo["previstas"] > limite:
        ritmo["acabaEm"] = (inicio + timedelta(days=math.ceil(limite / media) - 1)).isoformat()
    return ritmo
