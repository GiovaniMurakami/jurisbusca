"""Consulta pública de acórdãos do TRT-15.

A página do tribunal exige captcha. A busca usa a consulta sem autenticação da
jurisprudência nacional da Justiça do Trabalho, filtrada para o TRT-15.
"""

from __future__ import annotations

import json
import os
import secrets
import string
import urllib.error
from dataclasses import replace
import urllib.parse
import urllib.request
from datetime import datetime

from tjsp_cjsg.infra.busca.leitura import Decisao, Pagina, html_text
from tjsp_cjsg.infra.busca.pesquisa import SearchError, SearchParams, build_response, validate
from tjsp_cjsg.dominio.entidade.corte import TRT15

SEARCH_URL = (
    "https://jurisprudencia.jt.jus.br/jurisprudencia-nacional-backend/api/no-auth/pesquisa"
)
FONTE = "https://jurisprudencia.jt.jus.br/jurisprudencia-nacional/pesquisa"
PJE = "https://pje.trt15.jus.br/consultaprocessual/detalhe-processo/"
_ORIGEM = "https://jurisprudencia.jt.jus.br"
_PAGE_SIZE = 10
_EMENTA_LIMITE = 4000
_DATE = "%d/%m/%Y"
_ISO = "%Y-%m-%d"


class TrtClient:
    """GET da consulta pública. O portal recusa um User-Agent que não pareça navegador."""

    def __init__(self, user_agent: str | None = None) -> None:
        contact = os.environ.get("TJSP_CONTACT", "consulta-pontual")
        self.user_agent = user_agent or (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:128.0) "
            f"Gecko/20100101 Firefox/128.0 tjsp-jurisprudencia/0.1 ({contact})"
        )
        self._opener = urllib.request.build_opener()

    def get_json(self, url: str) -> tuple[int, object]:
        request = urllib.request.Request(url, headers=self._headers(), method="GET")
        try:
            with self._opener.open(request, timeout=20) as response:
                return response.status, _decode(response.read())
        except urllib.error.HTTPError as exc:
            return exc.code, _decode(exc.read())
        except urllib.error.URLError as exc:
            raise SearchError("O TRT-15 não respondeu.") from exc

    def _headers(self) -> dict[str, str]:
        return {
            "User-Agent": self.user_agent,
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "pt-BR,pt;q=0.9",
            "Origin": _ORIGEM,
            "Referer": f"{_ORIGEM}/jurisprudencia-nacional/home",
        }


def search_trt(
    params: SearchParams,
    *,
    client: TrtClient | None = None,
    today,
    sleeper,
) -> dict:
    validate(params, today=today, tribunal=TRT15)
    texto, somente = _texto(params)
    sleeper(1)
    url = f"{SEARCH_URL}?{urllib.parse.urlencode(_query(params, texto, somente))}"
    status, body = (client or TrtClient()).get_json(url)
    if status == 429:
        raise SearchError("O TRT-15 limitou as consultas deste endereço. Tente de novo mais tarde.")
    if status == 403:
        raise SearchError("O TRT-15 recusou a consulta automática.")
    if status != 200 or not isinstance(body, dict):
        raise SearchError("O TRT-15 não devolveu a consulta.")
    total = body.get("quantidadeTotal")
    if not isinstance(total, int):
        raise SearchError("O TRT-15 não devolveu o total da consulta.")
    documentos = body.get("documentos") or []
    decisoes = tuple(
        _decisao(item, params.tipo) for item in documentos if isinstance(item, dict)
    )
    consulta = params
    if params.processo:
        consulta = replace(params, ementa="", livre="")
    elif params.ementa:
        consulta = replace(params, livre="")
    payload = build_response(
        consulta,
        "",
        fonte=FONTE,
        resultados_por_pagina=_PAGE_SIZE,
        tribunal=TRT15,
        parsed=Pagina(total=total, decisoes=decisoes),
    )
    notas = []
    if params.inicio:
        notas.append("No TRT-15 o período filtra a data de juntada.")
    if params.ementa and params.livre:
        notas.append("O campo livre não entra na consulta do TRT-15; a busca usou a ementa.")
    if notas:
        aviso = payload.get("aviso", "")
        payload["aviso"] = f"{aviso} {' '.join(notas)}".strip()
    return payload


def _texto(params: SearchParams) -> tuple[str, bool]:
    if params.processo:
        return params.processo, False
    if params.ementa:
        return params.ementa, True
    livre = params.livre
    if params.aspas and livre and not (livre.startswith('"') and livre.endswith('"')):
        livre = f'"{livre}"'
    return livre, False


def _query(params: SearchParams, texto: str, somente: bool) -> dict[str, str]:
    alfabeto = string.ascii_lowercase + string.digits
    query = {
        "texto": texto,
        "colecao": "acordaos" if params.tipo == "A" else "decisoesmonocraticas",
        "sessionId": "_" + "".join(secrets.choice(alfabeto) for _ in range(7)),
        "page": str(params.pagina - 1),
        "size": str(_PAGE_SIZE),
        "tribunais": TRT15,
        "ordenacao": "mais_recente",
    }
    if params.tipo == "A":
        query["temEmenta"] = "true"
    if somente:
        query["pesquisaSomenteNasEmentas"] = "true"
    if params.inicio:
        query["dataInicio"] = _iso(params.inicio)
        query["dataFim"] = _iso(params.fim)
    return query


def _decisao(item: dict, tipo: str) -> Decisao:
    processo = str(item.get("numeroProcesso") or "")
    ementa, truncada = _ementa(item, tipo)
    orgao = item.get("turma") if tipo == "A" else item.get("orgaoJulgador")
    relator = item.get("relator") or item.get("nomeRedator") or ""
    identificador = item.get("idDocumentoAcordao") if tipo == "A" else item.get("idDocumento")
    return Decisao(
        processo=processo,
        cd_acordao=str(identificador or ""),
        classe=str(item.get("classeProcesso") or ""),
        assunto="",
        relator=str(relator),
        comarca="",
        orgao_julgador=str(orgao or ""),
        data_julgamento=str(item.get("dataJulgamento") or ""),
        data_publicacao=str(item.get("dataJuntada") or ""),
        ementa=ementa,
        ementa_truncada=truncada,
        link=f"{PJE}{processo}" if processo else FONTE,
    )


def _ementa(item: dict, tipo: str) -> tuple[str, bool]:
    bruto = item.get("ementa") if tipo == "A" else item.get("conteudoDocumento")
    if not isinstance(bruto, str) or not bruto.strip():
        return "", False
    texto = html_text(bruto)
    if tipo == "D" and len(texto) > _EMENTA_LIMITE:
        return texto[:_EMENTA_LIMITE].rstrip(), True
    return texto, False


def _iso(value: str) -> str:
    return datetime.strptime(value, _DATE).strftime(_ISO)


def _decode(raw: bytes) -> object:
    text = raw.decode("utf-8", errors="replace")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return text
