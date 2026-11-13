"""Soma um evento no contador do dia, sem cookie, sem IP e sem dado de quem visitou."""

from tjsp_cjsg.casos_de_uso.apoio import epoca
from tjsp_cjsg.casos_de_uso.assinatura.consumo import hoje
from tjsp_cjsg.dominio.entidade.painel import CANAIS, EVENTOS, GUARDA_EVENTO
from tjsp_cjsg.dominio.gateway.repositorio import Store

# Eventos que só a função conta. O site não manda estes.
DA_FUNCAO = ("checkout",)

CHAVE = "METRICA"


class RegistrarEvento:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "RegistrarEvento":
        return RegistrarEvento(repositorio)

    def executar(self, evento: str, canal: str = "direto", *, do_site: bool = True) -> None:
        aceitos = EVENTOS if do_site else EVENTOS + DA_FUNCAO
        if evento not in aceitos:
            raise ValueError("Esse evento não é contado.")
        canal = canal if canal in CANAIS else "outro"
        self.repositorio.somar(CHAVE, f"{hoje().isoformat()}#{evento}#{canal}", "total", ttl=epoca() + GUARDA_EVENTO)
