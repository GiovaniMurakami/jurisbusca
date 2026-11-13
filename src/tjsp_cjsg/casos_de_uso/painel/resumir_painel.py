"""Resume o funil e os acessos do período para quem administra o JurisBusca."""

from datetime import date, datetime, time, timedelta

from tjsp_cjsg.casos_de_uso.assinatura.consumo import BRASILIA, hoje
from tjsp_cjsg.casos_de_uso.painel.receita import receita
from tjsp_cjsg.casos_de_uso.painel.registrar_evento import CHAVE
from tjsp_cjsg.dominio.entidade.painel import CANAIS, PERIODOS, pode_ver
from tjsp_cjsg.dominio.entidade.plano import PLANOS
from tjsp_cjsg.dominio.erros import AuthError
from tjsp_cjsg.dominio.gateway.repositorio import Store

EVENTOS_DA_SERIE = ("visita", "comecar", "entrar", "planos", "checkout")
RECENTES = 20


class ResumirPainel:
    def __init__(self, repositorio: Store, pagamento) -> None:
        self.repositorio = repositorio
        self.pagamento = pagamento

    @staticmethod
    def criar(repositorio: Store, pagamento) -> "ResumirPainel":
        return ResumirPainel(repositorio, pagamento)

    def executar(self, email: str | None, dias: int = 30) -> dict:
        if not pode_ver(email):
            raise AuthError("O painel é só de quem administra o JurisBusca.", 403)
        dias = dias if dias in PERIODOS else 30
        fim = hoje()
        inicio = fim - timedelta(days=dias - 1)
        datas = [(inicio + timedelta(days=passo)).isoformat() for passo in range(dias)]
        serie, canais = self._eventos(inicio, fim)
        contas = self._contas()
        mensagens, quem_usou, origens = self._consumo(inicio, fim)
        novas = [conta for conta in contas if conta["criado"] and inicio <= conta["criado"] <= fim]
        for dia in datas:
            serie.setdefault(dia, {})
        for conta in novas:
            serie[conta["criado"].isoformat()]["cadastros"] = serie[conta["criado"].isoformat()].get("cadastros", 0) + 1
        for dia, total in mensagens.items():
            serie[dia]["mensagens"] = total
        total = {evento: sum(serie[dia].get(evento, 0) for dia in datas) for evento in EVENTOS_DA_SERIE}
        return {
            "dias": dias,
            "inicio": inicio.isoformat(),
            "fim": fim.isoformat(),
            "serie": [{"dia": dia, **serie[dia]} for dia in datas],
            "canais": {canal: canais.get(canal, 0) for canal in CANAIS if canais.get(canal)},
            "funil": [
                {"etapa": "Visitas à página inicial", "total": total["visita"]},
                {"etapa": "Cliques em Começar", "total": total["comecar"]},
                {"etapa": "Cadastros", "total": len(novas)},
                {"etapa": "E-mail confirmado", "total": sum(1 for conta in novas if conta["confirmado"])},
                {"etapa": "Primeira mensagem", "total": sum(1 for conta in novas if conta["email"] in quem_usou)},
                {"etapa": "Checkout aberto", "total": total["checkout"]},
                {"etapa": "Plano pago", "total": sum(1 for conta in novas if conta["pago"])},
            ],
            "totais": {
                "visitas": total["visita"],
                "cliquesEntrar": total["entrar"],
                "cliquesPlanos": total["planos"],
                "mensagens": sum(mensagens.values()),
                "contas": len(contas),
                "pagantes": sum(1 for conta in contas if conta["pago"]),
            },
            "origens": origens,
            "planos": _por_plano(contas),
            "receita": receita(self.pagamento, datetime.combine(inicio, time.min, BRASILIA)),
            "recentes": [_publica(conta) for conta in sorted(novas, key=lambda conta: conta["criadoEm"], reverse=True)[:RECENTES]],
        }

    def _eventos(self, inicio: date, fim: date) -> tuple[dict[str, dict[str, int]], dict[str, int]]:
        serie: dict[str, dict[str, int]] = {}
        canais: dict[str, int] = {}
        for item in self.repositorio.query_pk(CHAVE):
            partes = str(item.get("sk") or "").split("#")
            if len(partes) != 3 or not inicio.isoformat() <= partes[0] <= fim.isoformat():
                continue
            dia, evento, canal = partes
            quantos = int(item.get("total") or 0)
            serie.setdefault(dia, {})[evento] = serie.get(dia, {}).get(evento, 0) + quantos
            if evento == "visita":
                canais[canal] = canais.get(canal, 0) + quantos
        return serie, canais

    def _contas(self) -> list[dict]:
        agora = datetime.now(BRASILIA)
        contas = []
        for item in self.repositorio.varrer("PROFILE"):
            if not str(item.get("pk") or "").startswith("USER#"):
                continue
            criado = _data(item.get("createdAt"))
            fim = _instante(item.get("periodoFim"))
            plano = str(item.get("plano") or "") if fim and fim > agora else ""
            contas.append(
                {
                    "email": str(item.get("email") or item["pk"][5:]),
                    "criado": criado,
                    "criadoEm": str(item.get("createdAt") or ""),
                    "confirmado": item.get("emailVerificado") is not False,
                    "plano": plano or "sem plano",
                    "pago": plano in PLANOS and PLANOS[plano].publicado and not PLANOS[plano].gratuito,
                }
            )
        return contas

    def _consumo(self, inicio: date, fim: date) -> tuple[dict[str, int], set[str], dict[str, int]]:
        mensagens: dict[str, int] = {}
        quem_usou: set[str] = set()
        origens: dict[str, int] = {}
        for item in self.repositorio.varrer("CONSUMO#"):
            quem_usou.update(str(email) for email in (item.get("pessoas") or {}))
            no_periodo = False
            for dia, quantos in (item.get("dias") or {}).items():
                if inicio.isoformat() <= str(dia) <= fim.isoformat():
                    mensagens[str(dia)] = mensagens.get(str(dia), 0) + int(quantos)
                    no_periodo = True
            if no_periodo:
                for origem, quantos in (item.get("origens") or {}).items():
                    origens[str(origem)] = origens.get(str(origem), 0) + int(quantos)
        return mensagens, quem_usou, origens


def _por_plano(contas: list[dict]) -> dict[str, int]:
    planos: dict[str, int] = {}
    for conta in contas:
        planos[conta["plano"]] = planos.get(conta["plano"], 0) + 1
    return dict(sorted(planos.items(), key=lambda par: -par[1]))


def _publica(conta: dict) -> dict:
    return {
        "email": conta["email"],
        "criado": conta["criadoEm"],
        "confirmado": conta["confirmado"],
        "plano": conta["plano"],
    }


def _instante(valor) -> datetime | None:
    try:
        momento = datetime.fromisoformat(str(valor or ""))
    except ValueError:
        return None
    return momento if momento.tzinfo else momento.replace(tzinfo=BRASILIA)


def _data(valor) -> date | None:
    momento = _instante(valor)
    return momento.astimezone(BRASILIA).date() if momento else None
