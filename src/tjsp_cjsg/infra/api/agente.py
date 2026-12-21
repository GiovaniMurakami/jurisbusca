"""A chamada ao harness do agente e a resposta montada a partir do retorno da ferramenta."""

from __future__ import annotations

import os

from tjsp_cjsg.casos_de_uso.consulta.contexto import _consulta, _corte, _estruturado, anotar_desfecho, anotar_filtros
from tjsp_cjsg.casos_de_uso.consulta.resposta import (
    _estouro,
    _limite_de_geracao,
    _texto_da_consulta,
    estrutura_da_consulta,
    incluir_ementas,
)
from tjsp_cjsg.casos_de_uso.consulta.resultado import ultima_consulta, ultimos_filtros
from tjsp_cjsg.dominio.entidade.ferramenta import instrucao_da_corte
from tjsp_cjsg.infra.api.andamento import registrar_etapa
from tjsp_cjsg.infra.api.leitura import primeira_pagina
from tjsp_cjsg.infra.busca.sinal import tipo_da_falha


def com_tribunal(pergunta: str, tribunal: str) -> str:
    if not tribunal:
        return pergunta
    linha = instrucao_da_corte(tribunal)
    if not pergunta:
        return linha
    return f"{linha}\n\n{pergunta}"


def mensagem(pergunta: str, documento: str) -> str:
    if not documento:
        return pergunta
    pedido = pergunta or (
        "Identifique a controvérsia deste texto e busque jurisprudência do TJSP "
        "com os termos jurídicos centrais."
    )
    return (
        f"{pedido}\n\n"
        "Texto extraído de um arquivo enviado pela pessoa. "
        "Sirva apenas para escolher os termos da busca. Não copie dados pessoais na resposta.\n\n"
        f"{documento}"
    )


def perguntar_ao_agente(pergunta: str, sessao: str, documento: str = "", client=None) -> str:
    import tjsp_cjsg.chat as entrada

    return entrada.perguntar(pergunta, sessao, documento)


def perguntar(pergunta: str, sessao: str, documento: str = "", client=None) -> str:
    _consulta.set({})
    _estruturado.set(None)
    harness_arn = os.environ["HARNESS_ARN"]
    agent = client or _client()
    registrar_etapa("O agente está montando a busca")
    response = agent.invoke_harness(
        harnessArn=harness_arn,
        runtimeSessionId=sessao,
        messages=[{"role": "user", "content": [{"text": mensagem(pergunta, documento)}]}],
    )
    parts: list[str] = []
    tool_blocks: dict[int, list[str]] = {}
    tool_json: list[object] = []
    estourou = False
    try:
        for event in response["stream"]:
            block = event.get("contentBlockDelta") or {}
            delta = block.get("delta") or {}
            if "text" in delta:
                parts.append(delta["text"])
            index = block.get("contentBlockIndex", 0)
            for piece in delta.get("toolResult") or []:
                if not isinstance(piece, dict):
                    continue
                if not tool_blocks and not tool_json:
                    registrar_etapa("O tribunal respondeu; montando a resposta")
                if piece.get("text"):
                    tool_blocks.setdefault(index, []).append(str(piece["text"]))
                if piece.get("json") is not None:
                    tool_json.append(piece["json"])
            parada = (event.get("messageStop") or {}).get("stopReason")
            if parada and _limite_de_geracao(parada):
                estourou = True
            error = (
                event.get("validationException")
                or event.get("internalServerException")
                or event.get("runtimeClientError")
            )
            if error:
                if _estouro(error):
                    estourou = True
                    break
                raise RuntimeError(str(error))
    except Exception as exc:
        if not _estouro(exc):
            raise
        estourou = True
    anotar_filtros(ultimos_filtros(tool_blocks, tool_json))
    consulta = primeira_pagina(pergunta, ultima_consulta(tool_blocks, tool_json))
    anotar_filtros(consulta.get("filtros") or {})
    _anotar_busca_do_agente(consulta, tool_blocks, tool_json)
    if estourou and not consulta["decisoes"]:
        raise RuntimeError("maximum token")
    # Com decisões, a resposta sai da ferramenta. O texto do modelo não entra.
    if consulta["decisoes"]:
        resposta = _texto_da_consulta(consulta)
        _estruturado.set(estrutura_da_consulta(consulta))
    else:
        resposta = "".join(parts).strip()
    return incluir_ementas(
        resposta,
        consulta["decisoes"],
        total=consulta["total"],
        mostradas=consulta["mostradas"],
        filtros=consulta["filtros"],
        ampla=consulta["busca_ampla"],
    )


def _anotar_busca_do_agente(consulta: dict, tool_blocks: dict[int, list[str]], tool_json: list[object]) -> None:
    filtros = consulta.get("filtros") or {}
    corte = str(filtros.get("tribunal") or _corte.get() or "TJSP")
    classe = str(filtros.get("classe_nome") or filtros.get("classe") or "")
    total = consulta.get("total")
    if consulta.get("decisoes") or (isinstance(total, int) and total > 0):
        anotar_desfecho(corte, "ok", total=int(total or len(consulta.get("decisoes") or [])), classe=classe, ampla=bool(consulta.get("busca_ampla")))
    elif total == 0:
        anotar_desfecho(corte, "vazia", total=0, classe=classe)
    elif tool_blocks or tool_json:
        bruto = " ".join("".join(partes) for partes in tool_blocks.values()) or str(tool_json[-1])
        anotar_desfecho(corte, "erro", erro=tipo_da_falha(bruto), classe=classe)


def erro_publico(exc: Exception) -> str:
    if _limite_de_geracao(exc):
        return (
            "A consulta ficou longa demais para esta página. "
            "Envie de novo ou peça um recorte, como um período ou uma classe."
        )
    return "A consulta não foi concluída. Tente de novo em instantes."


def _client():
    import boto3
    from botocore.config import Config

    return boto3.client(
        "bedrock-agentcore",
        region_name=os.environ.get("AWS_REGION", "us-east-1"),
        config=Config(
            retries={"total_max_attempts": 3, "mode": "adaptive"},
            connect_timeout=5,
            read_timeout=140,
        ),
    )
