"""Leitura pública de uma conversa compartilhada."""

from tjsp_cjsg.casos_de_uso.apoio import tabela
from tjsp_cjsg.casos_de_uso.conversa.apoio import da_conta, mensagens
from tjsp_cjsg.dominio.erros import AuthError
from tjsp_cjsg.dominio.gateway.repositorio import Store


class LerCompartilhamento:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "LerCompartilhamento":
        return LerCompartilhamento(repositorio)

    def executar(self, token: str) -> dict:
        share = self.repositorio.get(f"SHARE#{token}", "SHARE")
        if share is None:
            raise AuthError("Este link não está mais disponível.", 404)
        try:
            item = da_conta(self.repositorio, str(share["email"]), str(share["conversationId"]))
        except AuthError as exc:
            raise AuthError("Este link não está mais disponível.", 404) from exc
        return {
            "titulo": item.get("title") or "Nova conversa",
            "mensagens": mensagens(self.repositorio, str(share["conversationId"])),
        }


def ler_compartilhamento(token: str, store: Store | None = None) -> dict:
    return LerCompartilhamento.criar(tabela(store)).executar(token)
