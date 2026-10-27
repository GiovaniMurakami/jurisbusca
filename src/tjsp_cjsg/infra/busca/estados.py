"""Leitura das cortes estaduais fora do e-SAJ.

Cada leitor devolve o mesmo formato de decisão. O link é o endereço que a
página pública daquela corte usa para abrir o julgado. Corte com captcha ou
sem lista pública estável responde com erro, sem contornar a verificação.
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

from tjsp_cjsg.infra.busca.leitura import Decisao, Pagina, html_text
from tjsp_cjsg.infra.busca.pesquisa import SearchError, SearchParams, build_response, validate
from tjsp_cjsg.dominio.entidade.corte import OUTRAS, codigo_tribunal

_PAGE = 20
_EMENTA_LIMITE = 8000
_BA = "https://jurisprudenciaws.tjba.jus.br"
_DF = "https://jurisdf.tjdft.jus.br"
_ES = "https://sistemas.tjes.jus.br/consulta-jurisprudencia"
_PA = "https://jurisprudencia.tjpa.jus.br"
_SC = "https://eproc1g.tjsc.jus.br/eproc/externo_controlador.php"

_SC_PROCESSO = re.compile(
    r'<a\b([^>]*\bclass="numero-processo"[^>]*)>(.*?)</a>',
    re.I | re.S,
)
_HREF = re.compile(r'\bhref="([^"]+)"', re.I)
_SC_VALOR = re.compile(
    r'class="resLabel"[^>]*>\s*([^<]+?)\s*</div>\s*<div class="resValue"[^>]*>(.*?)</div>',
    re.I | re.S,
)
_SC_CLASSE = re.compile(r"<span>\s*([^<]+?)\s*</span>", re.I)
_SC_TOTAL = re.compile(r"(\d[\d.]*)\s+registros?\s+encontrad", re.I)
_TAG = re.compile(r"<[^>]+>")


class EstadoClient:
    """HTTP das consultas estaduais. Vários portais recusam um agente sem cara de navegador."""

    def __init__(self, user_agent: str | None = None) -> None:
        contact = os.environ.get("TJSP_CONTACT", "https://www.jurisbusca.com.br")
        self.user_agent = user_agent or (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:128.0) "
            f"Gecko/20100101 Firefox/128.0 tjsp-jurisprudencia/0.1 ({contact})"
        )
        self._opener = urllib.request.build_opener()

    def exchange(
        self,
        method: str,
        url: str,
        body: bytes | None = None,
        headers: dict[str, str] | None = None,
    ) -> tuple[int, bytes]:
        merged = {
            "User-Agent": self.user_agent,
            "Accept": "application/json, text/html;q=0.8",
            "Accept-Language": "pt-BR,pt;q=0.9",
        }
        if headers:
            merged.update(headers)
        request = urllib.request.Request(url, data=body, headers=merged, method=method)
        try:
            with self._opener.open(request, timeout=12) as response:
                return response.status, response.read()
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read()
        except urllib.error.URLError as exc:
            raise SearchError("O tribunal não respondeu.") from exc


def search_estado(
    params: SearchParams,
    *,
    client: EstadoClient | None = None,
    today,
    sleeper,
) -> dict:
    codigo = codigo_tribunal(params.tribunal)
    validate(params, today=today, tribunal=codigo)
    corte = OUTRAS[codigo]
    if corte.mensagem:
        raise SearchError(corte.mensagem)
    if params.pagina > 1:
        sleeper(1)
    http = client or EstadoClient()
    return _LEITORES[corte.sistema](params, http)


def _ba(params: SearchParams, http: EstadoClient) -> dict:
    texto, consulta = _texto(params)
    filtro: dict = {
        "assunto": texto,
        "orgaos": [],
        "relatores": [],
        "classes": [],
        "segundoGrau": True,
        "turmasRecursais": True,
        "tipoAcordaos": params.tipo != "D",
        "tipoDecisoesMonocraticas": params.tipo == "D",
        "ordenadoPor": "dataPublicacao",
    }
    if params.inicio:
        filtro["dataInicial"] = _iso_z(params.inicio)
        filtro["dataFinal"] = _iso_z(params.fim)
    payload = {
        "query": (
            "query filter($decisaoFilter: DecisaoFilter!, $pageNumber: Int!, $itemsPerPage: Int!) {"
            " filter(decisaoFilter: $decisaoFilter, pageNumber: $pageNumber, itemsPerPage: $itemsPerPage) {"
            " decisoes { dataPublicacao relator { nome } orgaoJulgador { nome }"
            " classe { descricao } ementa hash numeroProcesso }"
            " itemCount } }"
        ),
        "variables": {
            "decisaoFilter": filtro,
            "pageNumber": params.pagina - 1,
            "itemsPerPage": _PAGE,
        },
    }
    data = _json(
        http,
        "POST",
        f"{_BA}/graphql",
        json.dumps(payload).encode(),
        {"Content-Type": "application/json"},
        "TJBA",
    )
    bloco = ((data.get("data") or {}).get("filter")) or {}
    if data.get("errors") and not bloco.get("decisoes"):
        raise SearchError("O TJBA não devolveu a lista de decisões.")
    decisoes = []
    for item in bloco.get("decisoes") or []:
        resumo = _resumo(item.get("hash") or "")
        link = f"{_BA}/inteiroTeor/{resumo}" if resumo else f"{_BA}/"
        decisoes.append(
            _decisao(
                processo=item.get("numeroProcesso") or "",
                classe=_nome(item.get("classe"), "descricao"),
                relator=_nome(item.get("relator"), "nome"),
                orgao=_nome(item.get("orgaoJulgador"), "nome"),
                julgamento=_data_iso(item.get("dataPublicacao") or ""),
                publicacao=_data_iso(item.get("dataPublicacao") or ""),
                ementa=item.get("ementa") or "",
                link=link,
            )
        )
    resposta = _pagina(params, decisoes, _inteiro(bloco.get("itemCount")), _PAGE, f"{_BA}/", "TJBA", consulta)
    if params.ementa and params.livre:
        _anexar(resposta, "No TJBA a busca usou a ementa.")
    return resposta


def _df(params: SearchParams, http: EstadoClient) -> dict:
    if params.inicio and params.inicio != params.fim:
        raise SearchError(
            "No TJDFT esta leitura não envia um intervalo. "
            "Repita a busca num único dia, ou sem inicio e fim."
        )
    texto, consulta = _texto(params)
    acessorios = []
    if params.inicio:
        acessorios.append({"campo": "dataJulgamento", "valor": _iso(params.inicio)})
    body = {
        "query": texto,
        "termosAcessorios": acessorios,
        "pagina": params.pagina,
        "tamanho": _PAGE,
        "sinonimos": False,
        "espelho": True,
        "inteiroTeor": False,
        "retornaInteiroTeor": False,
        "retornaTotalizacao": True,
    }
    data = _json(
        http,
        "POST",
        f"{_DF}/api/v1/pesquisa",
        json.dumps(body).encode(),
        {"Content-Type": "application/json"},
        "TJDFT",
    )
    hits = data.get("hits") or {}
    total = hits.get("value") if isinstance(hits, dict) else None
    decisoes = []
    for item in data.get("registros") or []:
        identificador = str(item.get("identificador") or "")
        resumo = str(item.get("uuid") or "")
        if identificador and resumo:
            link = f"{_DF}/acordaos/{identificador}/inteiro-teor/{resumo}"
        elif identificador:
            link = f"{_DF}/acordaos/{identificador}"
        else:
            link = f"{_DF}/"
        decisoes.append(
            _decisao(
                processo=item.get("processo") or "",
                classe="",
                relator=item.get("nomeRelator") or "",
                orgao=item.get("descricaoOrgaoJulgador") or "",
                julgamento=_data_iso(item.get("dataJulgamento") or ""),
                publicacao=_data_iso(item.get("dataPublicacao") or ""),
                ementa=item.get("ementa") or "",
                link=link,
            )
        )
    resposta = _pagina(params, decisoes, _inteiro(total), _PAGE, f"{_DF}/", "TJDFT", consulta)
    if params.inicio:
        _anexar(resposta, "No TJDFT o dia filtra a data do julgamento.")
    if params.tipo == "D":
        _anexar(resposta, "No TJDFT esta leitura devolve o conjunto da pesquisa pública.")
    return resposta


def _es(params: SearchParams, http: EstadoClient) -> dict:
    texto, consulta = _texto(params)
    nucleo = "pje2g_mono" if params.tipo == "D" else "pje2g"
    campos = {"core": nucleo, "q": texto, "page": params.pagina, "per_page": _PAGE}
    if params.inicio:
        campos["dataIni"] = _iso(params.inicio)
        campos["dataFim"] = _iso(params.fim)
    query = urllib.parse.urlencode(campos)
    data = _json(http, "GET", f"{_ES}/api/search?{query}", None, None, "TJES")
    decisoes = []
    for item in data.get("docs") or []:
        link = str(item.get("url_documento") or item.get("link_documento") or f"{_ES}/")
        decisoes.append(
            _decisao(
                processo=item.get("nr_processo") or "",
                classe=item.get("classe_judicial") or "",
                relator=item.get("magistrado") or "",
                orgao=item.get("orgao_julgador") or "",
                julgamento=_data_iso(item.get("dt_juntada") or ""),
                publicacao=_data_iso(item.get("dt_juntada") or ""),
                ementa=item.get("ementa") or item.get("ementa_html") or "",
                link=link,
            )
        )
    resposta = _pagina(params, decisoes, _inteiro(data.get("total")), _PAGE, f"{_ES}/", "TJES", consulta)
    _anexar(resposta, "No TJES a data é a de juntada.")
    return resposta


def _pa(params: SearchParams, http: EstadoClient) -> dict:
    texto, consulta = _texto(params)
    escopo = "inteiroTeor" if params.livre and not params.ementa and not params.processo else "ementa"
    body = {
        "query": texto,
        "queryType": "free",
        "queryScope": escopo,
        "page": params.pagina - 1,
        "size": _PAGE,
    }
    if params.inicio:
        body["dataJulgamentoInicio"] = _iso(params.inicio)
        body["dataJulgamentoFim"] = _iso(params.fim)
    data = _json(
        http,
        "POST",
        f"{_PA}/bff/api/decisoes/buscar",
        json.dumps(body).encode(),
        {
            "Content-Type": "application/json",
            "Origin": _PA,
            "Referer": f"{_PA}/",
        },
        "TJPA",
    )
    bloco = data.get("data") or {}
    decisoes = []
    for item in bloco.get("content") or []:
        identificador = str(item.get("id") or "")
        colegiado = _nome(item.get("orgaojulgadorcolegiado"), "nome")
        relator = _nome(item.get("orgaojulgador"), "nome")
        decisoes.append(
            _decisao(
                processo=item.get("numeroprocesso") or "",
                classe=_nome(item.get("classe"), "nome"),
                relator=relator,
                orgao=colegiado or relator,
                julgamento=_data_iso(item.get("datajulgamento") or ""),
                publicacao=_data_iso(item.get("datapublicacao") or ""),
                ementa=item.get("textoementa") or item.get("ementatextopuro") or "",
                link=f"{_PA}/documento/{identificador}" if identificador else f"{_PA}/",
            )
        )
    resposta = _pagina(
        params,
        decisoes,
        _inteiro(bloco.get("totalElements")),
        _PAGE,
        f"{_PA}/",
        "TJPA",
        consulta,
    )
    if params.inicio:
        _anexar(resposta, "No TJPA o período filtra a data do julgamento.")
    return resposta


def _sc(params: SearchParams, http: EstadoClient) -> dict:
    texto, consulta = _texto(params)
    campos = {
        "txtPesquisa": texto,
        "rdoCampo": "E",
        "txtProcesso": params.processo,
        "dtDecisaoInicio": params.inicio,
        "dtDecisaoFim": params.fim,
        "dtPublicacaoInicio": "",
        "dtPublicacaoFim": "",
        "hdnPaginaAtual": str(params.pagina),
        "numResultadosPorPagina": "10",
    }
    status, raw = http.exchange(
        "POST",
        f"{_SC}?acao=jurisprudencia@jurisprudencia/listar_resultados",
        urllib.parse.urlencode(campos).encode(),
        {"Content-Type": "application/x-www-form-urlencoded"},
    )
    if status == 403:
        raise SearchError("O TJSC recusou a consulta automática.")
    if status >= 400:
        raise SearchError(f"O TJSC respondeu com HTTP {status}.")
    html = _html(raw)
    if "numero-processo" not in html and _parece_verificacao(html):
        raise SearchError("O TJSC pediu verificação nesta consulta. Tente de novo daqui a pouco.")
    pagina = _parse_sc(html)
    resposta = build_response(
        consulta,
        "",
        fonte=f"{_SC}?acao=jurisprudencia@jurisprudencia/listar_resultados",
        resultados_por_pagina=10,
        tribunal="TJSC",
        parsed=pagina,
    )
    if params.inicio:
        _anexar(resposta, "No TJSC o período filtra a data da decisão.")
    if params.livre and not params.ementa:
        _anexar(resposta, "No TJSC esta leitura busca na ementa.")
    return resposta


_LEITORES = {"ba": _ba, "df": _df, "es": _es, "pa": _pa, "sc": _sc}


def _texto(params: SearchParams) -> tuple[str, SearchParams]:
    if params.ementa:
        return params.ementa, params
    if params.livre:
        livre = params.livre
        if params.aspas and not (livre.startswith('"') and livre.endswith('"')):
            livre = f'"{livre}"'
        return livre, params
    return params.processo, params


def _json(http: EstadoClient, method: str, url: str, body: bytes | None, headers, nome: str) -> dict:
    status, raw = http.exchange(method, url, body, headers)
    if status == 429:
        raise SearchError(f"O {nome} limitou as consultas deste endereço. Tente de novo mais tarde.")
    if status == 403:
        raise SearchError(f"O {nome} recusou a consulta automática.")
    if status >= 400:
        raise SearchError(f"O {nome} respondeu com HTTP {status}.")
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SearchError(f"O {nome} não devolveu a lista de decisões.") from exc
    if not isinstance(data, dict):
        raise SearchError(f"O {nome} não devolveu a lista de decisões.")
    return data


def _pagina(params, decisoes, total, tamanho, fonte, tribunal, consulta) -> dict:
    return build_response(
        consulta,
        "",
        fonte=fonte,
        resultados_por_pagina=tamanho,
        tribunal=tribunal,
        parsed=Pagina(total=total, decisoes=tuple(decisoes)),
    )


def _decisao(
    *,
    processo: str,
    classe: str,
    relator: str,
    orgao: str,
    julgamento: str,
    publicacao: str,
    ementa: str,
    link: str,
) -> Decisao:
    texto, cortada = _limite(html_text(str(ementa)))
    return Decisao(
        processo=_espaco(processo),
        cd_acordao="",
        classe=_espaco(classe),
        assunto="",
        relator=_espaco(relator),
        comarca="",
        orgao_julgador=_espaco(orgao),
        data_julgamento=julgamento,
        data_publicacao=publicacao,
        ementa=texto,
        ementa_truncada=cortada,
        link=link,
    )


def _parse_sc(html: str) -> Pagina:
    partes = _SC_PROCESSO.split(html)
    decisoes = []
    # split com dois grupos: [antes, attrs, miolo, depois, attrs, miolo, ...]
    for indice in range(1, len(partes), 3):
        attrs = partes[indice]
        miolo = partes[indice + 1] if indice + 1 < len(partes) else ""
        bloco = partes[indice + 2] if indice + 2 < len(partes) else ""
        href = _HREF.search(attrs)
        processo = _espaco(_TAG.sub(" ", miolo))
        processo = re.sub(r"/(?:SC|TJSC)$", "", processo, flags=re.I)
        link = href.group(1) if href else f"{_SC}?acao=jurisprudencia@jurisprudencia/listar_resultados"
        if link.startswith("/"):
            link = f"https://eproc1g.tjsc.jus.br{link}"
        rotulos = {_espaco(nome).upper(): _espaco(_TAG.sub(" ", valor)) for nome, valor in _SC_VALOR.findall(bloco)}
        classe = ""
        classe_match = _SC_CLASSE.search(bloco)
        if classe_match:
            classe = _espaco(classe_match.group(1))
            if " - " in classe:
                classe = classe.split(" - ", 1)[1].strip()
        decisoes.append(
            _decisao(
                processo=processo,
                classe=classe,
                relator=rotulos.get("RELATOR", ""),
                orgao=rotulos.get("ÓRGÃO JULGADOR") or rotulos.get("ORGAO JULGADOR", ""),
                julgamento=rotulos.get("DATA DO JULGAMENTO", ""),
                publicacao=rotulos.get("DATA DA PUBLICAÇÃO") or rotulos.get("DATA DA PUBLICACAO", ""),
                ementa=rotulos.get("EMENTA", ""),
                link=link,
            )
        )
    total_match = _SC_TOTAL.search(html)
    total = int(total_match.group(1).replace(".", "")) if total_match else None
    return Pagina(total=total, decisoes=tuple(decisoes))


def _html(raw: bytes) -> str:
    texto = raw.decode("utf-8", "replace")
    if texto.count("\ufffd") > 8:
        return raw.decode("latin-1")
    return texto


def _parece_verificacao(html: str) -> bool:
    baixo = html.lower()
    return "captcha" in baixo or "turnstile" in baixo


def _nome(valor, chave: str) -> str:
    if isinstance(valor, dict):
        return str(valor.get(chave) or "")
    return ""


def _resumo(valor: str) -> str:
    return valor if re.fullmatch(r"[A-Za-z0-9-]{8,}", valor or "") else ""


def _data_iso(valor: str) -> str:
    match = re.match(r"(\d{4})-(\d{2})-(\d{2})", valor or "")
    if not match:
        return ""
    ano, mes, dia = match.groups()
    return f"{dia}/{mes}/{ano}"


def _iso_z(br: str) -> str:
    return f"{_iso(br)}T03:00:00.000Z"


def _iso(br: str) -> str:
    dia, mes, ano = br.split("/")
    return f"{ano}-{mes}-{dia}"


def _inteiro(valor) -> int | None:
    if isinstance(valor, bool) or valor is None:
        return None
    if isinstance(valor, int):
        return valor
    if isinstance(valor, str) and valor.isdigit():
        return int(valor)
    return None


def _limite(texto: str) -> tuple[str, bool]:
    if len(texto) <= _EMENTA_LIMITE:
        return texto, False
    return texto[:_EMENTA_LIMITE].rstrip(), True


def _espaco(valor: str) -> str:
    return re.sub(r"\s+", " ", str(valor or "")).strip()


def _anexar(payload: dict, texto: str) -> None:
    atual = payload.get("aviso", "")
    payload["aviso"] = f"{atual} {texto}".strip()
