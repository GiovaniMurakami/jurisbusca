"""As etapas da consulta em curso, que a página lê enquanto espera a resposta."""

import time

from tjsp_cjsg.casos_de_uso.apoio import epoca
from tjsp_cjsg.casos_de_uso.conversa.apoio import da_conta
from tjsp_cjsg.dominio.gateway.repositorio import Store

_DURA = 10 * 60
_MAX_ETAPAS = 12


class RegistrarAndamento:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "RegistrarAndamento":
        return RegistrarAndamento(repositorio)

    def executar(self, conversation_id: str, texto: str, *, reiniciar: bool = False, envio: str = "") -> None:
        chave = (f"CONV#{conversation_id}", "ANDAMENTO")
        atual = None if reiniciar else self.repositorio.get(*chave)
        etapas = list((atual or {}).get("etapas") or [])
        etapas.append({"texto": texto[:160], "quando": int(time.time() * 1000)})
        self.repositorio.put(
            {
                "pk": chave[0],
                "sk": chave[1],
                "envio": envio if reiniciar else str((atual or {}).get("envio") or ""),
                "etapas": etapas[-_MAX_ETAPAS:],
                "ttl": epoca() + _DURA,
            }
        )


class LerAndamento:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "LerAndamento":
        return LerAndamento(repositorio)

    def executar(self, email: str, conversation_id: str, envio: str = "") -> dict:
        """Com o envio informado, só devolve as etapas daquele envio, não as da mensagem anterior."""
        da_conta(self.repositorio, email, conversation_id)
        item = self.repositorio.get(f"CONV#{conversation_id}", "ANDAMENTO")
        if item is None or int(item.get("ttl", 0)) < epoca():
            return {"etapas": []}
        if envio and str(item.get("envio") or "") != envio:
            return {"etapas": []}
        etapas = [
            {"texto": str(etapa.get("texto") or ""), "quando": int(etapa.get("quando") or 0)}
            for etapa in item.get("etapas") or []
        ]
        return {"etapas": etapas}
