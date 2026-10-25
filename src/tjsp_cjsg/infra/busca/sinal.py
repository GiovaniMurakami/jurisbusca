"""Conta cada consulta por corte e pelo tipo de falha.

A linha sai no formato que o CloudWatch lê como métrica. O texto da busca não entra.
"""

from __future__ import annotations

import json
import time


def registrar(tribunal: str, resultado: str, tipo: str) -> None:
    print(
        json.dumps(
            {
                "_aws": {
                    "Timestamp": int(time.time() * 1000),
                    "CloudWatchMetrics": [
                        {
                            "Namespace": "JurisBusca/Busca",
                            "Dimensions": [["tribunal", "tipo"]],
                            "Metrics": [{"Name": "Consultas", "Unit": "Count"}],
                        }
                    ],
                },
                "tribunal": tribunal or "TJSP",
                "tipo": tipo,
                "resultado": resultado,
                "Consultas": 1,
            },
            ensure_ascii=False,
        ),
        flush=True,
    )


def tipo_da_falha(mensagem: str) -> str:
    texto = mensagem.casefold()
    if "captcha" in texto or "verifica" in texto:
        return "verificacao"
    if "demorou" in texto or "não respondeu" in texto or "nao respondeu" in texto:
        return "sem_resposta"
    if "limitou" in texto:
        return "limite"
    if "recusou" in texto:
        return "recusa"
    if "http" in texto:
        return "http"
    if "não devolveu" in texto or "nao devolveu" in texto:
        return "leitura"
    return "erro"
