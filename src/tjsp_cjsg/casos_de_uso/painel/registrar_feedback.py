"""Guarda um feedback enviado dentro da aplicação para aparecer no painel e alimentar o feedbacks.md."""

from __future__ import annotations

import uuid

from tjsp_cjsg.casos_de_uso.apoio import agora
from tjsp_cjsg.dominio.entidade.painel import TIPOS_FEEDBACK
from tjsp_cjsg.dominio.gateway.repositorio import Store

CHAVE_FEEDBACK = "FEEDBACK"
MAX_FEEDBACK = 1000
MIN_FEEDBACK = 3


class RegistrarFeedback:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "RegistrarFeedback":
        return RegistrarFeedback(repositorio)

    def executar(self, email: str, mensagem: str, *, tipo: str = "sugestao", tribunal: str = "") -> dict:
        texto = str(mensagem or "").strip()
        if len(texto) < MIN_FEEDBACK:
            raise ValueError("Escreva pelo menos algumas palavras no feedback.")
        if len(texto) > MAX_FEEDBACK:
            raise ValueError("O feedback passou de 1000 caracteres.")
        escolhido = str(tipo or "sugestao").strip().lower()
        if escolhido not in TIPOS_FEEDBACK:
            escolhido = "sugestao"
        corte = str(tribunal or "").strip().upper()[:16]
        momento = agora()
        identificador = uuid.uuid4().hex[:8]
        item = {
            "pk": CHAVE_FEEDBACK,
            "sk": f"{momento}#{identificador}",
            "id": identificador,
            "email": email.strip().lower(),
            "tipo": escolhido,
            "mensagem": texto,
            "tribunal": corte,
            "criadoEm": momento,
        }
        self.repositorio.put(item)
        return {"id": identificador, "criadoEm": momento}
