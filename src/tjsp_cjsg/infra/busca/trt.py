"""Consulta pública de acórdãos dos TRTs.

A página de cada tribunal exige captcha. A busca usa a consulta sem autenticação da
jurisprudência nacional da Justiça do Trabalho, filtrada para a região pedida.
"""

from __future__ import annotations

import json
import os
import re
import secrets
import string
import unicodedata
import urllib.error
from dataclasses import replace
import urllib.parse
import urllib.request
from datetime import datetime

from tjsp_cjsg.infra.busca.classes_da_corte import siglas_do_trabalho
from tjsp_cjsg.infra.busca.leitura import Decisao, Pagina, html_text
from tjsp_cjsg.infra.busca.pesquisa import SearchError, SearchParams, build_response, texto_repete, validate
from tjsp_cjsg.dominio.entidade.corte import TRT15, TRTS, codigo_tribunal, rotulo_trt

SEARCH_URL = (
    "https://jurisprudencia.jt.jus.br/jurisprudencia-nacional-backend/api/no-auth/pesquisa"
)
FONTE = "https://jurisprudencia.jt.jus.br/jurisprudencia-nacional/pesquisa"
def base_pje(codigo: str) -> str:
    return f"https://pje.trt{TRTS[codigo].numero}.jus.br/consultaprocessual/detalhe-processo/"


PJE = base_pje(TRT15)
_ORIGEM = "https://jurisprudencia.jt.jus.br"
_PAGE_SIZE = 10
_EMENTA_LIMITE = 4000
_DATE = "%d/%m/%Y"
_ISO = "%Y-%m-%d"


class TrtClient:
    """GET da consulta pública. O portal recusa um User-Agent que não pareça navegador."""

    def __init__(self, user_agent: str | None = None, *, rotulo: str = "TRT-15") -> None:
        contact = os.environ.get("TJSP_CONTACT", "https://www.jurisbusca.com.br")
        self.rotulo = rotulo
        self.user_agent = user_agent or (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:128.0) "
            f"Gecko/20100101 Firefox/128.0 tjsp-jurisprudencia/0.1 ({contact})"
        )
        self._opener = urllib.request.build_opener()

    def get_json(self, url: str) -> tuple[int, object]:
        request = urllib.request.Request(url, headers=self._headers(), method="GET")
        try:
            with self._opener.open(request, timeout=12) as response:
                return response.status, _decode(response.read())
        except urllib.error.HTTPError as exc:
            return exc.code, _decode(exc.read())
        except urllib.error.URLError as exc:
            raise SearchError(f"O {self.rotulo} não respondeu.") from exc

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
    codigo = codigo_tribunal(params.tribunal)
    if codigo not in TRTS:
        raise SearchError(f"A consulta do TRT não atende {codigo}.")
    rotulo = rotulo_trt(codigo)
    validate(params, today=today, tribunal=codigo)
    texto, somente = _texto(params)
    sleeper(1)
    url = f"{SEARCH_URL}?{urllib.parse.urlencode(_query(codigo, params, texto, somente))}"
    status, body = (client or TrtClient(rotulo=rotulo)).get_json(url)
    if status == 429:
        raise SearchError(f"O {rotulo} limitou as consultas deste endereço. Tente de novo mais tarde.")
    if status == 403:
        raise SearchError(f"O {rotulo} recusou a consulta automática.")
    if status != 200 or not isinstance(body, dict):
        raise SearchError(f"O {rotulo} não devolveu a consulta.")
    total = body.get("quantidadeTotal")
    if not isinstance(total, int):
        raise SearchError(f"O {rotulo} não devolveu o total da consulta.")
    documentos = body.get("documentos") or []
    decisoes = tuple(
        _decisao(item, params.tipo, texto, codigo) for item in documentos if isinstance(item, dict)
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
        tribunal=codigo,
        parsed=Pagina(total=total, decisoes=decisoes),
        classe_nome=params.classe if siglas_do_trabalho(params.classe) else "",
    )
    notas = []
    if params.inicio:
        notas.append(f"No {rotulo} o período filtra a data de juntada.")
    if params.ementa and params.livre:
        notas.append(f"O campo livre não entra na consulta do {rotulo}; a busca usou a ementa.")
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


def _query(codigo: str, params: SearchParams, texto: str, somente: bool) -> dict[str, str]:
    alfabeto = string.ascii_lowercase + string.digits
    query = {
        "texto": _frase(texto) if somente else texto,
        "colecao": "acordaos" if params.tipo == "A" else "decisoesmonocraticas",
        "sessionId": "_" + "".join(secrets.choice(alfabeto) for _ in range(7)),
        "page": str(params.pagina - 1),
        "size": str(_PAGE_SIZE),
        "tribunais": codigo,
        "ordenacao": "mais_recente",
    }
    if params.inicio:
        query["dataInicio"] = _iso(params.inicio)
        query["dataFim"] = _iso(params.fim)
    siglas = siglas_do_trabalho(params.classe)
    if siglas:
        query["classeProcesso"] = ",".join(siglas)
    return query


def _frase(texto: str) -> str:
    """A API descarta palavras comuns e, com o filtro de ementa, devolve total zero.

    Até três palavras úteis vão numa frase. Um tema maior vira uma palavra entre aspas
    de cada vez, para o acréscimo de "também" continuar encontrando julgados.
    OU e NÃO ficam como o e-SAJ espera.
    """
    limpo = texto.strip()
    if not limpo or (limpo.startswith('"') and limpo.endswith('"')):
        return limpo
    if re.search(r"\b(?:OU|NÃO)\b", limpo):
        return limpo
    uteis = [palavra for palavra in limpo.split() if len(palavra) >= 4]
    if len(uteis) <= 1:
        return limpo
    if len(uteis) <= 3:
        return f'"{limpo}"'
    return " ".join(f'"{palavra}"' for palavra in uteis)


def _decisao(item: dict, tipo: str, consulta: str, codigo: str) -> Decisao:
    processo = str(item.get("numeroProcesso") or "")
    ementa, truncada = _ementa(item, tipo, consulta)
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
        link=f"{base_pje(codigo)}{processo}" if processo else FONTE,
    )


def _ementa(item: dict, tipo: str, consulta: str) -> tuple[str, bool]:
    bruto = item.get("ementa") if tipo == "A" else item.get("conteudoDocumento")
    oficial = html_text(bruto) if isinstance(bruto, str) else ""
    if tipo != "A":
        if oficial and len(oficial) > _EMENTA_LIMITE:
            return oficial[:_EMENTA_LIMITE].rstrip(), True
        return oficial, False
    if oficial and texto_repete(oficial, consulta):
        return oficial, False
    trecho, cortado = _trecho_do_acordao(item, consulta)
    if oficial and trecho:
        return f"{oficial}\n\nTrecho do acórdão: {trecho}", cortado
    if trecho:
        return f"O tribunal não trouxe a ementa. Trecho do acórdão: {trecho}", cortado
    return oficial, False


def _trecho_do_acordao(item: dict, consulta: str) -> tuple[str, bool]:
    corpo = item.get("textoAcordao") or item.get("highlightTextoAcordao") or ""
    if not isinstance(corpo, str) or not corpo.strip():
        return "", False
    texto = html_text(corpo)
    if not texto or not texto_repete(texto, consulta):
        return "", False
    return _trecho(texto, consulta)


def _trecho(texto: str, consulta: str) -> tuple[str, bool]:
    if len(texto) <= _EMENTA_LIMITE:
        return texto, False
    baixo = _sem_acento(texto)
    inicio = 0
    for palavra in consulta.replace('"', " ").split():
        if len(palavra) < 4:
            continue
        indice = _indice_do_termo(baixo, _sem_acento(palavra))
        if indice >= 0:
            inicio = max(0, indice - 180)
            break
    return texto[inicio : inicio + _EMENTA_LIMITE].strip(), True


def _indice_do_termo(texto: str, termo: str) -> int:
    achado = re.search(rf"(?<![a-z0-9]){re.escape(termo)}(?![a-z0-9])", texto)
    if achado:
        return achado.start()
    return texto.find(termo)


def _sem_acento(texto: str) -> str:
    partes = []
    for char in texto:
        base = unicodedata.normalize("NFKD", char)
        base = "".join(item for item in base if not unicodedata.combining(item))
        partes.append((base or char).casefold())
    return "".join(partes)


def _iso(value: str) -> str:
    return datetime.strptime(value, _DATE).strftime(_ISO)


def _decode(raw: bytes) -> object:
    text = raw.decode("utf-8", errors="replace")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return text
