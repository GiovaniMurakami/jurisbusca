"""Pausa a leitura de um tribunal depois que ele limita, recusa ou pede verificação.

A pausa vale para todas as pessoas: cada uma tentando de novo parece insistência
do mesmo endereço. Os TRTs saem do mesmo portal e pausam juntos. Sem tabela, a
busca segue sem pausa.
"""

from __future__ import annotations

import json
import os
import time

from tjsp_cjsg.dominio.entidade.corte import TRTS
from tjsp_cjsg.dominio.gateway.repositorio import Store

PAUSA_SEGUNDOS = 600
BLOQUEIOS = frozenset({"limite", "recusa", "verificacao"})

_repositorio: Store | None = None


def usar(store: Store | None) -> None:
    global _repositorio
    _repositorio = store


def chave(codigo: str) -> str:
    return "TRT" if codigo in TRTS else codigo


def pausada(codigo: str, *, agora: float | None = None) -> str:
    """A frase da pausa quando a corte está pausada. Vazio quando a leitura segue."""
    tabela = _tabela()
    if tabela is None:
        return ""
    try:
        item = tabela.get(f"PAUSA#{chave(codigo)}", "PAUSA")
    except Exception:
        return ""
    if not item or float(item.get("ttl") or 0) <= (agora if agora is not None else time.time()):
        return ""
    nome = "dos TRTs" if chave(codigo) == "TRT" else f"do {codigo}"
    return (
        f"A leitura {nome} está em pausa por alguns minutos, porque o tribunal "
        "limitou a consulta automática. Tente de novo daqui a pouco."
    )


def pausar(codigo: str, tipo: str, *, agora: float | None = None) -> None:
    if tipo not in BLOQUEIOS:
        return
    _sinal(codigo, tipo)
    tabela = _tabela()
    if tabela is None:
        return
    momento = agora if agora is not None else time.time()
    try:
        tabela.put(
            {
                "pk": f"PAUSA#{chave(codigo)}",
                "sk": "PAUSA",
                "tribunal": codigo,
                "tipo": tipo,
                "ttl": int(momento + PAUSA_SEGUNDOS),
            }
        )
    except Exception:
        return


def _sinal(codigo: str, tipo: str) -> None:
    print(
        json.dumps(
            {
                "_aws": {
                    "Timestamp": int(time.time() * 1000),
                    "CloudWatchMetrics": [
                        {
                            "Namespace": "JurisBusca/Busca",
                            "Dimensions": [["estagio"], ["estagio", "tribunal"]],
                            "Metrics": [{"Name": "Bloqueios", "Unit": "Count"}],
                        }
                    ],
                },
                "estagio": os.environ.get("ESTAGIO", "production"),
                "tribunal": codigo,
                "tipo": tipo,
                "Bloqueios": 1,
            },
            ensure_ascii=False,
        ),
        flush=True,
    )


def _tabela() -> Store | None:
    if _repositorio is not None:
        return _repositorio
    if not os.environ.get("TABLE_NAME"):
        return None
    from tjsp_cjsg.infra.dynamodb.repositorio import get_store

    try:
        return get_store()
    except Exception:
        return None
