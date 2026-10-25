"""Grava a pergunta e a resposta no fio."""

import time

from tjsp_cjsg.casos_de_uso.apoio import agora, tabela
from tjsp_cjsg.casos_de_uso.conversa.apoio import da_conta, mensagens, visao
from tjsp_cjsg.dominio.gateway.repositorio import Store


class RegistrarTroca:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "RegistrarTroca":
        return RegistrarTroca(repositorio)

    def executar(
        self,
        email: str,
        conversation_id: str,
        pergunta: str,
        resposta: str,
        *,
        anexo: bool,
        tribunal: str = "",
        filtros: dict | None = None,
        etapa: str = "",
    ) -> dict:
        item = da_conta(self.repositorio, email, conversation_id)
        moment = agora()
        base = time.time_ns()
        user_text = pergunta.strip() or "Arquivo anexado"
        self.repositorio.put(
            {
                "pk": f"CONV#{conversation_id}",
                "sk": f"MSG#{base:020d}",
                "role": "user",
                "text": user_text,
                "anexo": anexo,
                "tribunal": tribunal,
                "createdAt": moment,
            }
        )
        self.repositorio.put(
            {
                "pk": f"CONV#{conversation_id}",
                "sk": f"MSG#{base + 1:020d}",
                "role": "assistant",
                "text": resposta,
                "createdAt": moment,
            }
        )
        title = item.get("title") or "Nova conversa"
        if title == "Nova conversa" and pergunta.strip():
            title = pergunta.strip()[:80]
        item["title"] = title
        item["preview"] = resposta.strip()[:140]
        item["updatedAt"] = moment
        if filtros:
            item["filtros"] = {str(chave): str(valor) for chave, valor in filtros.items() if str(valor).strip()}
        if etapa in {"filtro", "pesquisa"}:
            item["etapa"] = etapa
        self.repositorio.put(item)
        return {**visao(item), "mensagens": mensagens(self.repositorio, conversation_id)}


def add_exchange(
    email: str,
    conversation_id: str,
    pergunta: str,
    resposta: str,
    *,
    anexo: bool,
    tribunal: str = "",
    filtros: dict | None = None,
    etapa: str = "",
    store: Store | None = None,
) -> dict:
    return RegistrarTroca.criar(tabela(store)).executar(
        email,
        conversation_id,
        pergunta,
        resposta,
        anexo=anexo,
        tribunal=tribunal,
        filtros=filtros,
        etapa=etapa,
    )
