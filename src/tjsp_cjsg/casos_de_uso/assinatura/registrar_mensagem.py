"""Conta uma mensagem usada no período, atualiza a atividade da conta e guarda o desfecho da 1ª busca."""

from tjsp_cjsg.casos_de_uso.apoio import agora
from tjsp_cjsg.casos_de_uso.assinatura.apoio import repositorio
from tjsp_cjsg.casos_de_uso.assinatura.consumo import registrar_busca_sem_cobranca, registrar_consumo
from tjsp_cjsg.casos_de_uso.assinatura.titular import titular
from tjsp_cjsg.casos_de_uso.consulta.contexto import montar_desfecho
from tjsp_cjsg.dominio.gateway.repositorio import Store


def _guardar_primeira_busca(perfil: dict, busca: dict | None, momento: str) -> None:
    if not busca or not busca.get("tribunal"):
        return
    atual = perfil.get("primeiraBusca")
    if not isinstance(atual, dict) or (atual.get("status") == "filtro" and busca.get("status") != "filtro"):
        perfil["primeiraBusca"] = {**busca, "em": momento}


class RegistrarMensagem:
    def __init__(self, repositorio_conta: Store) -> None:
        self.repositorio = repositorio_conta

    @staticmethod
    def criar(repositorio_conta: Store) -> "RegistrarMensagem":
        return RegistrarMensagem(repositorio_conta)

    def executar(self, email: str, origem: str = "pagina", busca: dict | None = None) -> None:
        dono, item = titular(self.repositorio, email)
        if item is None:
            return
        momento = agora()
        item["usadas"] = int(item.get("usadas") or 0) + 1
        proprio = item if dono == email else self.repositorio.get(f"USER#{email}", "PROFILE")
        if proprio is not None:
            proprio["mensagensEnviadas"] = int(proprio.get("mensagensEnviadas") or 0) + 1
            proprio["ultimaAtividadeEm"] = momento
            proprio["ultimaMensagemEm"] = momento
            _guardar_primeira_busca(proprio, busca, momento)
        self.repositorio.put(item)
        if proprio is not None and dono != email:
            self.repositorio.put(proprio)
        registrar_consumo(self.repositorio, dono, email, item, origem, busca)

    def falhou(self, email: str, tribunal: str, erro: str = "agente") -> None:
        """Quando a consulta quebra antes de responder, não gasta crédito, mas registra o travamento."""
        dono, item = titular(self.repositorio, email)
        if item is None:
            return
        momento = agora()
        busca = montar_desfecho(tribunal or "TJSP", "erro", erro=erro)
        proprio = item if dono == email else self.repositorio.get(f"USER#{email}", "PROFILE")
        if proprio is not None:
            proprio["ultimaAtividadeEm"] = momento
            _guardar_primeira_busca(proprio, busca, momento)
            self.repositorio.put(proprio)
        registrar_busca_sem_cobranca(self.repositorio, dono, item, busca)


def registrar_mensagem(email: str, store: Store | None = None, origem: str = "pagina", busca: dict | None = None) -> None:
    RegistrarMensagem.criar(repositorio(store)).executar(email, origem, busca)
