"""Casos de uso da conversa. A rota não grava na tabela."""

from tjsp_cjsg.casos_de_uso.conta.regras import (
    add_exchange,
    arquivar_conversa,
    compartilhar_conversa,
    create_conversation,
    delete_conversation,
    get_conversation,
    harness_session_id,
    ler_compartilhamento,
    list_conversations,
    rotate_harness_session,
)
from tjsp_cjsg.dominio.gateway.repositorio import Store


class _Caso:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio


class ListarConversas(_Caso):
    @staticmethod
    def criar(repositorio: Store) -> "ListarConversas":
        return ListarConversas(repositorio)

    def executar(self, email: str, *, arquivadas: bool = False) -> list[dict]:
        return list_conversations(email, arquivadas=arquivadas, store=self.repositorio)


class CriarConversa(_Caso):
    @staticmethod
    def criar(repositorio: Store) -> "CriarConversa":
        return CriarConversa(repositorio)

    def executar(self, email: str) -> dict:
        return create_conversation(email, self.repositorio)


class BuscarConversa(_Caso):
    @staticmethod
    def criar(repositorio: Store) -> "BuscarConversa":
        return BuscarConversa(repositorio)

    def executar(self, email: str, conversation_id: str) -> dict:
        return get_conversation(email, conversation_id, self.repositorio)


class ApagarConversa(_Caso):
    @staticmethod
    def criar(repositorio: Store) -> "ApagarConversa":
        return ApagarConversa(repositorio)

    def executar(self, email: str, conversation_id: str) -> None:
        delete_conversation(email, conversation_id, self.repositorio)


class ArquivarConversa(_Caso):
    @staticmethod
    def criar(repositorio: Store) -> "ArquivarConversa":
        return ArquivarConversa(repositorio)

    def executar(self, email: str, conversation_id: str, arquivada: bool) -> dict:
        return arquivar_conversa(email, conversation_id, arquivada, self.repositorio)


class CompartilharConversa(_Caso):
    @staticmethod
    def criar(repositorio: Store) -> "CompartilharConversa":
        return CompartilharConversa(repositorio)

    def executar(self, email: str, conversation_id: str) -> str:
        return compartilhar_conversa(email, conversation_id, self.repositorio)


class LerCompartilhamento(_Caso):
    @staticmethod
    def criar(repositorio: Store) -> "LerCompartilhamento":
        return LerCompartilhamento(repositorio)

    def executar(self, token: str) -> dict:
        return ler_compartilhamento(token, self.repositorio)


class RegistrarTroca(_Caso):
    @staticmethod
    def criar(repositorio: Store) -> "RegistrarTroca":
        return RegistrarTroca(repositorio)

    def executar(self, email: str, conversation_id: str, pergunta: str, resposta: str, *, anexo: bool, tribunal: str = "") -> dict:
        return add_exchange(
            email,
            conversation_id,
            pergunta,
            resposta,
            anexo=anexo,
            tribunal=tribunal,
            store=self.repositorio,
        )


class SessaoDoAgente(_Caso):
    @staticmethod
    def criar(repositorio: Store) -> "SessaoDoAgente":
        return SessaoDoAgente(repositorio)

    def executar(self, email: str, conversation_id: str) -> str:
        return harness_session_id(email, conversation_id, self.repositorio)


class TrocarSessaoDoAgente(_Caso):
    @staticmethod
    def criar(repositorio: Store) -> "TrocarSessaoDoAgente":
        return TrocarSessaoDoAgente(repositorio)

    def executar(self, email: str, conversation_id: str) -> None:
        rotate_harness_session(email, conversation_id, self.repositorio)
