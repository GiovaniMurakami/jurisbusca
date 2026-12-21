"""Conta cada consulta por corte e pelo tipo de falha.

A linha sai no formato que o CloudWatch lê como métrica. O texto da busca não entra.
"""

from __future__ import annotations

import json
import time
import urllib.parse
from contextlib import contextmanager
from typing import Iterator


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


@contextmanager
def causa_da_falha(request) -> Iterator[None]:
    """Registra por que a conexão com o tribunal caiu e deixa a exceção seguir.

    O texto "O e-SAJ não respondeu" junta DNS, recusa, reset e TLS. Esta linha guarda
    a causa real: a classe da exceção, o motivo, o tempo gasto e o endereço sem a
    query nem o corpo, para o texto da busca não entrar. `scripts/diagnosticar_esaj.py`
    lê estas linhas.
    """
    inicio = time.monotonic()
    try:
        yield
    except Exception as exc:
        motivo = getattr(exc, "reason", None)
        if motivo is None or isinstance(motivo, str):
            motivo = exc
        endereco = urllib.parse.urlsplit(request.full_url)
        print(
            json.dumps(
                {
                    "_aws": {
                        "Timestamp": int(time.time() * 1000),
                        "CloudWatchMetrics": [
                            {
                                "Namespace": "JurisBusca/Busca",
                                "Dimensions": [["host", "causa"]],
                                "Metrics": [{"Name": "FalhasDeRede", "Unit": "Count"}],
                            }
                        ],
                    },
                    "evento": "falha_de_rede",
                    "host": endereco.netloc,
                    "caminho": endereco.path,
                    "metodo": request.get_method(),
                    "causa": type(motivo).__name__,
                    "erro": str(motivo)[:200],
                    "errno": getattr(motivo, "errno", None),
                    "ms": int((time.monotonic() - inicio) * 1000),
                    "FalhasDeRede": 1,
                },
                ensure_ascii=False,
            ),
            flush=True,
        )
        raise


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
