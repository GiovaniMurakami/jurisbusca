"""Consulta de uma página de jurisprudência no e-SAJ."""

from __future__ import annotations

import http.cookiejar
import os
import re
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, replace
from datetime import date, datetime

from tjsp_cjsg.dominio.entidade.corte import ESAJ, OUTRAS, TRTS, codigo_tribunal, tribunais_aceitos
from tjsp_cjsg.dominio.erros import SearchError
from tjsp_cjsg.infra.busca.classes import resolve_classe
from tjsp_cjsg.infra.busca.classes_da_corte import classe_filtra
from tjsp_cjsg.infra.busca.leitura import Pagina, parse_page
from tjsp_cjsg.infra.busca.pausa import pausada, pausar
from tjsp_cjsg.infra.busca.sinal import causa_da_falha, registrar, tipo_da_falha

CONSULTA_URL = "https://esaj.tjsp.jus.br/cjsg/consultaCompleta.do"
_DATE = "%d/%m/%Y"
_MAX_PAGE = 3
_BROAD_TOTAL = 40
_TIMEOUT_SECONDS = 8
_STOPWORDS = {
    "aos", "as", "ate", "após", "caso", "casos", "com", "como", "das", "de",
    "do", "dos", "em", "entre", "essa", "esse", "esta", "este", "foi", "forma",
    "mais", "menos", "nas", "no", "nos", "ou", "para", "pela", "pelas", "pelo",
    "pelos", "por", "qual", "quais", "que", "sem", "ser", "seu", "sobre", "sua",
    "são", "ter", "uma",
}


@dataclass(frozen=True)
class SearchParams:
    livre: str = ""
    ementa: str = ""
    processo: str = ""
    aspas: bool = False
    classe: str = ""
    assunto: str = ""
    orgao_julgador: str = ""
    comarca: str = ""
    inicio: str = ""
    fim: str = ""
    tipo: str = "A"
    pagina: int = 1
    tribunal: str = ""

    @classmethod
    def from_mapping(cls, payload: dict) -> SearchParams:
        source = payload.get("arguments") if isinstance(payload.get("arguments"), dict) else payload
        return cls(
            livre=_text(source.get("livre")),
            ementa=_text(source.get("ementa")),
            processo=_text(source.get("processo")),
            aspas=_bool(source.get("aspas")),
            classe=_text(source.get("classe")),
            assunto=_text(source.get("assunto")),
            orgao_julgador=_text(source.get("orgao_julgador")),
            comarca=_text(source.get("comarca")),
            inicio=_text(source.get("inicio")),
            fim=_text(source.get("fim")),
            tipo=_text(source.get("tipo")) or "A",
            pagina=_page(source.get("pagina")),
            tribunal=_text(source.get("tribunal")),
        )


class EsajClient:
    """Cliente HTTP com o cookie da sessão de busca."""

    def __init__(self, user_agent: str | None = None) -> None:
        contact = os.environ.get("TJSP_CONTACT", "https://www.jurisbusca.com.br")
        self.user_agent = user_agent or os.environ.get(
            "TJSP_USER_AGENT",
            f"tjsp-jurisprudencia/0.1 ({contact})",
        )
        cookies = http.cookiejar.CookieJar()
        self._opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cookies))

    def post_form(self, url: str, fields: list[tuple[str, str]]) -> str:
        data = urllib.parse.urlencode(fields).encode()
        request = urllib.request.Request(
            url,
            data=data,
            headers=self._headers(),
            method="POST",
        )
        return self._read(request)

    def get(self, url: str) -> str:
        request = urllib.request.Request(url, headers=self._headers(), method="GET")
        return self._read(request)

    def _headers(self) -> dict[str, str]:
        return {
            "User-Agent": self.user_agent,
            "Accept": "text/html; charset=utf-8",
            "Accept-Language": "pt-BR,pt;q=0.9",
        }

    def _read(self, request: urllib.request.Request) -> str:
        try:
            with causa_da_falha(request), self._opener.open(request, timeout=_TIMEOUT_SECONDS) as response:
                raw = response.read()
                charset = response.headers.get_content_charset() or "utf-8"
        except urllib.error.HTTPError as exc:
            if exc.code == 429:
                raise SearchError("O e-SAJ limitou as consultas deste endereço. Tente de novo mais tarde.") from exc
            if exc.code == 403:
                raise SearchError("O e-SAJ recusou a consulta automática.") from exc
            raise SearchError(f"O e-SAJ respondeu com HTTP {exc.code}.") from exc
        except urllib.error.URLError as exc:
            if isinstance(exc.reason, TimeoutError):
                raise SearchError("O e-SAJ demorou para responder.") from exc
            raise SearchError("O e-SAJ não respondeu.") from exc
        return raw.decode(charset, errors="replace")


def _so_na_ementa(params: SearchParams) -> SearchParams:
    """Tema solto vai na ementa. livre só permanece como expressão literal."""
    if params.aspas or not params.livre:
        return params
    if params.ementa:
        return replace(params, livre="")
    return replace(params, ementa=params.livre, livre="")


def _sem_codigo_local(params: SearchParams, codigo: str) -> SearchParams:
    """Assunto, órgão e comarca por código só existem no e-SAJ de São Paulo. A classe também vale no TRT, pela sigla."""
    if codigo == "TJSP":
        return params
    if not any((params.classe, params.assunto, params.orgao_julgador, params.comarca)):
        return params
    classe = params.classe if classe_filtra(params.classe, codigo) else ""
    ementa = params.ementa or ("" if classe else params.classe)
    return replace(params, ementa=ementa, classe=classe, assunto="", orgao_julgador="", comarca="")


def search(
    params: SearchParams,
    *,
    client: EsajClient | None = None,
    today: date | None = None,
    sleeper=time.sleep,
    teto: int | None = None,
) -> dict:
    params = _so_na_ementa(params)
    try:
        codigo = codigo_tribunal(params.tribunal)
    except KeyError as exc:
        registrar("", "erro", "tribunal")
        raise SearchError(f"tribunal aceita {tribunais_aceitos()}.") from exc
    params = _sem_codigo_local(params, codigo)
    aviso = pausada(codigo)
    if aviso:
        registrar(codigo, "erro", "pausa")
        raise SearchError(aviso)
    if codigo in TRTS:
        from tjsp_cjsg.infra.busca.trt import search_trt

        http_trt = client if client is not None and hasattr(client, "get_json") else None
        try:
            payload = search_trt(
                params,
                client=http_trt,
                today=today or date.today(),
                sleeper=sleeper,
            )
        except SearchError as exc:
            _falhou(codigo, exc)
            raise
        registrar(codigo, "ok", "ok")
        return payload
    if codigo in OUTRAS:
        from tjsp_cjsg.infra.busca.estados import search_estado

        http_estado = client if client is not None and hasattr(client, "exchange") else None
        try:
            payload = search_estado(
                params,
                client=http_estado,
                today=today or date.today(),
                sleeper=sleeper,
            )
        except SearchError as exc:
            _falhou(codigo, exc, pausa=not OUTRAS[codigo].mensagem)
            raise
        registrar(codigo, "ok", "ok")
        return payload
    tribunal = ESAJ[codigo]
    validate(params, today=today or date.today(), tribunal=codigo)
    if codigo in ESAJ:
        classe_codigo, classe_nome = resolve_classe(params.classe)
    else:
        classe_codigo, classe_nome = "", ""
    http = client or EsajClient()
    base = tribunal.base

    def ler() -> dict:
        posted = http.post_form(f"{base}/resultadoCompleta.do", _form(params, classe_codigo))
        if params.pagina == 1:
            page_html = http.get(_page_url(base, params.tipo, 1))
        else:
            sleeper(1)
            warmup = http.get(_page_url(base, params.tipo, 2))
            if params.pagina == 2:
                page_html = warmup
            else:
                sleeper(1)
                page_html = http.get(_page_url(base, params.tipo, params.pagina))
        if _looks_blocked(page_html) and not _looks_blocked(posted):
            page_html = posted
        elif "fundocinza1" not in page_html and "fundocinza1" in posted:
            page_html = posted
        if _looks_blocked(page_html):
            raise SearchError("O e-SAJ pediu captcha nesta consulta. Tente de novo daqui a pouco.")
        return build_response(
            params,
            page_html,
            classe_codigo=classe_codigo,
            classe_nome=classe_nome,
            fonte=f"{base}/consultaCompleta.do",
            tribunal=codigo,
            parsed=parse_page(page_html, base=base),
            teto=teto,
        )

    try:
        payload = ler()
    except SearchError as exc:
        if "não respondeu" not in str(exc):
            _falhou(codigo, exc)
            raise
        sleeper(1)
        try:
            payload = ler()
        except SearchError as segunda:
            _falhou(codigo, segunda)
            raise
    registrar(codigo, "ok", "ok")
    return payload


def _falhou(codigo: str, exc: SearchError, *, pausa: bool = True) -> None:
    tipo = tipo_da_falha(str(exc))
    registrar(codigo, "erro", tipo)
    if pausa:
        pausar(codigo, tipo)


def build_response(
    params: SearchParams,
    page_html: str,
    *,
    classe_codigo: str = "",
    classe_nome: str = "",
    fonte: str = CONSULTA_URL,
    resultados_por_pagina: int = 20,
    tribunal: str = "TJSP",
    parsed: Pagina | None = None,
    teto: int | None = None,
) -> dict:
    page = parsed if parsed is not None else parse_page(page_html)
    broad = page.total is not None and page.total > _BROAD_TOTAL
    relevant, omitted = _relevant(page.decisoes, f"{params.ementa} {params.livre}")
    limite = resultados_por_pagina if teto is None else teto
    shown = relevant[:limite]
    payload = {
        "fonte": fonte,
        "pagina": params.pagina,
        "resultados_por_pagina": resultados_por_pagina,
        "total": page.total,
        "busca_ampla": broad,
        "filtros": _filtros(params, classe_codigo, classe_nome, tribunal),
        "decisoes": [item.as_dict() for item in shown],
    }
    if not relevant and page.decisoes:
        payload["aviso"] = (
            "Nenhuma ementa desta página contém os termos da busca. "
            "Não cite estas decisões. Busque de novo na ementa, com duas ou "
            "três palavras do tema, sem a frase inteira."
        )
    elif omitted:
        aviso = (
            f"A página tinha {len(page.decisoes)} decisões. {omitted} não repetem "
            "os termos da busca na ementa e foram omitidas. Cite somente as que ficaram."
        )
        if page.total is not None:
            aviso = (
                f"O campo total vale {page.total}. Diga esse número como a quantidade encontrada. "
                f"Não diga que a consulta encontrou {len(shown)}. "
                + aviso
            )
        payload["aviso"] = aviso
    elif broad:
        payload["aviso"] = (
            "A busca é ampla. A primeira frase começa com A busca é ampla, "
            f"diz que o total é {page.total} e sugere termos mais específicos "
            "que se repetem nestas ementas. "
            f"Não diga que a consulta encontrou {len(shown)}. "
            "As decisões desta resposta são uma amostra. "
            "Cite no máximo estas "
            f"{len(shown)} decisões, com processo, classe, órgão, data e o link. "
            "Não escreva a ementa nem um resumo: a função cola o texto inteiro, "
            "logo depois da linha do processo. "
            "Continue a conversa com naturalidade. O título é Próximos passos. "
            "Escreva: Caso queira explorar mais julgados ou refinar a busca, dá para ajustar o recorte e manter o tema. "
            "Depois, as linhas - Período, - Classe e - Expressão mais específica, cada uma na própria linha. "
            "Termine com: Se precisar de outro recorte, é só dizer. "
            "Se a pessoa responder com um desses recortes, repita a ementa, "
            "a classe e os demais campos de filtros e acrescente só o recorte. "
            "Um período, como semana passada, vai em inicio e fim, não na ementa. "
            "Não transcreva mais decisões do que estas. "
            "Em cada próximo passo, depois dos dois pontos, dê uma sugestão concreta "
            "tirada destas decisões: um ano, uma classe e uma expressão mais específica."
        )
    elif page.total is not None and len(shown) < page.total:
        payload["aviso"] = (
            f"O campo total vale {page.total}. Diga esse número como a quantidade encontrada. "
            f"Não diga que a consulta encontrou {len(shown)}. "
            "As decisões desta resposta são as desta página. "
            "Não escreva a ementa nem um resumo."
        )
    return payload


def _relevant(decisoes: list, query: str) -> tuple[list, int]:
    terms = _content_terms(query)
    if not terms:
        return decisoes, 0
    ou = " ou " in f" {_fold(query)} "
    kept = [item for item in decisoes if _ementa_has_terms(item.ementa, terms, ou=ou)]
    return kept, len(decisoes) - len(kept)


def _content_terms(query: str) -> list[str]:
    positivo = re.split(r"\bnao\b", _fold(query), maxsplit=1)[0]
    terms: list[str] = []
    for word in re.findall(r"[a-z0-9]+", positivo):
        if len(word) < 4 or word in _STOPWORDS or word in {"nao", "ou"} or word in terms:
            continue
        terms.append(word)
    return terms


def _ementa_has_terms(ementa: str, terms: list[str], *, ou: bool = False) -> bool:
    text = _fold(ementa)
    hits = sum(1 for term in terms if term in text)
    needed = 1 if ou or len(terms) == 1 else 2
    return hits >= needed


def texto_repete(texto: str, consulta: str) -> bool:
    terms = _content_terms(consulta)
    if not terms:
        return True
    ou = " ou " in f" {_fold(consulta)} "
    return _ementa_has_terms(texto, terms, ou=ou)


def _fold(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text)
    without_marks = "".join(char for char in normalized if not unicodedata.combining(char))
    return without_marks.lower()


def validate(params: SearchParams, *, today: date, tribunal: str = "TJSP") -> None:
    if not any((params.livre, params.ementa, params.processo, params.inicio)):
        raise SearchError("Informe um texto em livre ou ementa, ou o número do processo.")
    if params.tipo not in {"A", "D"}:
        raise SearchError("tipo deve ser A para acórdão ou D para decisão monocrática.")
    if params.pagina < 1 or params.pagina > _MAX_PAGE:
        raise SearchError("pagina deve estar entre 1 e 3.")
    if bool(params.inicio) != bool(params.fim):
        raise SearchError("Informe inicio e fim juntos, no formato DD/MM/AAAA.")
    if params.inicio:
        start = _parse_date(params.inicio, "inicio")
        end = _parse_date(params.fim, "fim")
        if start > end:
            raise SearchError("inicio não pode ser posterior a fim.")
        if end > today or start > today:
            raise SearchError("A data do julgamento não pode ser futura.")
    if tribunal in ESAJ:
        resolve_classe(params.classe)


def _filtros(
    params: SearchParams,
    classe_codigo: str,
    classe_nome: str,
    tribunal: str = "TJSP",
) -> dict:
    filtros: dict[str, str | int] = {}
    if params.livre:
        filtros["livre"] = params.livre
    if params.ementa:
        filtros["ementa"] = params.ementa
    if params.processo:
        filtros["processo"] = params.processo
    if classe_codigo:
        filtros["classe"] = classe_codigo
    if classe_nome:
        filtros["classe_nome"] = classe_nome
    if params.assunto:
        filtros["assunto"] = params.assunto
    if params.orgao_julgador:
        filtros["orgao_julgador"] = params.orgao_julgador
    if params.comarca:
        filtros["comarca"] = params.comarca
    if params.inicio:
        filtros["inicio"] = params.inicio
        filtros["fim"] = params.fim
    if params.tipo != "A":
        filtros["tipo"] = params.tipo
    if params.pagina != 1:
        filtros["pagina"] = params.pagina
    if tribunal != "TJSP":
        filtros["tribunal"] = tribunal
    return filtros


def _form(params: SearchParams, classe_codigo: str = "") -> list[tuple[str, str]]:
    livre = params.livre
    if params.aspas and livre and not (livre.startswith('"') and livre.endswith('"')):
        livre = f'"{livre}"'
    return [
        ("dados.buscaInteiroTeor", livre),
        ("dados.pesquisarComSinonimos", "N"),
        ("dados.buscaEmenta", params.ementa),
        ("dados.nuProcOrigem", params.processo),
        ("dados.nuRegistro", ""),
        ("classesTreeSelection.values", classe_codigo),
        ("classesTreeSelection.text", ""),
        ("assuntosTreeSelection.values", params.assunto),
        ("assuntosTreeSelection.text", ""),
        ("secoesTreeSelection.values", params.orgao_julgador),
        ("secoesTreeSelection.text", ""),
        ("cdComarca", params.comarca),
        ("dados.dtJulgamentoInicio", params.inicio),
        ("dados.dtJulgamentoFim", params.fim),
        ("dados.dtRegistroInicio", ""),
        ("dados.dtRegistroFim", ""),
        ("dados.origensSelecionadas", "T"),
        ("tipoDecisaoSelecionados", params.tipo),
        ("dados.ordenacao", "dtPublicacao"),
    ]


def _page_url(base: str, tipo: str, pagina: int) -> str:
    query = urllib.parse.urlencode({"tipoDeDecisao": tipo, "pagina": pagina})
    return f"{base}/trocaDePagina.do?{query}"


def _parse_date(value: str, field: str) -> date:
    try:
        parsed = datetime.strptime(value, _DATE).date()
    except ValueError as exc:
        raise SearchError(f"{field} deve estar no formato DD/MM/AAAA.") from exc
    return parsed


def _looks_blocked(page_html: str) -> bool:
    lowered = page_html.lower()
    return "captcha" in lowered or "recaptcha" in lowered


def _text(value: object) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "sim", "s"}
    return bool(value) if value is not None else False


def _page(value: object) -> int:
    if value is None or value == "":
        return 1
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise SearchError("pagina deve ser um número inteiro.") from exc
