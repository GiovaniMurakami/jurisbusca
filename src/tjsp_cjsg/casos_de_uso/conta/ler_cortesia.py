"""O link de cortesia que o painel cria: a conta cadastrada por ele abre o primeiro mês com mais mensagens."""

from datetime import datetime, timezone

from tjsp_cjsg.dominio.gateway.repositorio import Store

PK = "PAINEL#CORTESIA"
MAXIMO_MENSAGENS = 1000


class LerCortesia:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "LerCortesia":
        return LerCortesia(repositorio)

    def executar(self, token: object) -> dict | None:
        """As mensagens do link, se ele ainda vale. Link vencido, desativado ou esgotado devolve None."""
        texto = str(token or "").strip()
        if not texto or len(texto) > 64:
            return None
        item = self.repositorio.get(PK, texto)
        if item is None or item.get("ativo") is False:
            return None
        validade = str(item.get("validade") or "")
        if validade and _instante(validade) <= datetime.now(timezone.utc):
            return None
        limite = int(item.get("limite") or 0)
        if limite and int(item.get("cadastros") or 0) >= limite:
            return None
        mensagens = int(item.get("mensagens") or 0)
        if mensagens <= 0:
            return None
        return {"token": texto, "mensagens": min(mensagens, MAXIMO_MENSAGENS), "validade": validade}


def _instante(texto: str) -> datetime:
    try:
        instante = datetime.fromisoformat(texto.replace("Z", "+00:00"))
    except ValueError:
        return datetime.min.replace(tzinfo=timezone.utc)
    return instante if instante.tzinfo else instante.replace(tzinfo=timezone.utc)
