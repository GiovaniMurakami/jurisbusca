"""Leitura do HTML de resultado do e-SAJ (consulta CJSG)."""

from __future__ import annotations

import html
import re
from dataclasses import dataclass

_DECISION_SPLIT = re.compile(r'<tr class="fundocinza1">', re.I)
_TOTAL = re.compile(
    r'id="totalResultadoAba(?:RetornoFiltro)?-[AD]"[^>]*value="(\d+)"',
    re.I,
)
_TJSP = "https://esaj.tjsp.jus.br/cjsg"
_PROCESSO = re.compile(
    r'<a class="esajLinkLogin downloadEmenta"([^>]*)>\s*([^<]+)',
    re.I,
)
_ATTR = re.compile(r'\b(cdAcordao|cdForo)="(\d+)"', re.I)
_EMENTA = re.compile(
    r'class="mensagemSemFormatacao"\s*>(.*?)</div>',
    re.I | re.S,
)
_TAG = re.compile(r"<[^>]+>")
_SPACE = re.compile(r"[ \t\r\f\v]+")
_BLANK_LINES = re.compile(r"\n\s*\n+")


@dataclass(frozen=True)
class Decisao:
    processo: str
    cd_acordao: str
    classe: str
    assunto: str
    relator: str
    comarca: str
    orgao_julgador: str
    data_julgamento: str
    data_publicacao: str
    ementa: str
    ementa_truncada: bool
    link: str

    def as_dict(self) -> dict[str, str | bool]:
        return {
            "processo": self.processo,
            "cd_acordao": self.cd_acordao,
            "classe": self.classe,
            "assunto": self.assunto,
            "relator": self.relator,
            "comarca": self.comarca,
            "orgao_julgador": self.orgao_julgador,
            "data_julgamento": self.data_julgamento,
            "data_publicacao": self.data_publicacao,
            "ementa": self.ementa,
            "ementa_truncada": self.ementa_truncada,
            "link": self.link,
        }


@dataclass(frozen=True)
class Pagina:
    total: int | None
    decisoes: tuple[Decisao, ...]


def parse_page(page_html: str, *, base: str = _TJSP) -> Pagina:
    total_match = _TOTAL.search(page_html)
    total = int(total_match.group(1)) if total_match else None
    blocks = _DECISION_SPLIT.split(page_html)[1:]
    return Pagina(
        total=total,
        decisoes=tuple(parse_decision(block, base=base) for block in blocks),
    )


def parse_decision(block: str, *, base: str = _TJSP) -> Decisao:
    processo_match = _PROCESSO.search(block)
    attrs = dict(_ATTR.findall(processo_match.group(1))) if processo_match else {}
    cd_acordao = attrs.get("cdAcordao", "")
    cd_foro = attrs.get("cdForo") or "0"
    processo = _collapse(processo_match.group(2)) if processo_match else ""
    classe_assunto = _label_value(block, "Classe/Assunto:")
    classe, _, assunto = classe_assunto.partition(" / ")
    ementa, truncated = _ementa(block)
    return Decisao(
        processo=processo,
        cd_acordao=cd_acordao,
        classe=classe,
        assunto=assunto,
        relator=_label_value(block, "Relator(a):"),
        comarca=_label_value(block, "Comarca:"),
        orgao_julgador=_label_value(block, "Órgão julgador:"),
        data_julgamento=_label_value(block, "Data do julgamento:"),
        data_publicacao=_label_value(block, "Data de publicação:"),
        ementa=ementa,
        ementa_truncada=truncated,
        link=_link(cd_acordao, cd_foro, base),
    )


def _link(cd_acordao: str, cd_foro: str = "0", base: str = _TJSP) -> str:
    root = base.rstrip("/")
    if not cd_acordao:
        return f"{root}/consultaCompleta.do"
    # Sem cdForo o e-SAJ responde que não exibiu a decisão. casChecked abre o PDF
    # sem passar pela checagem de login, que depende de JavaScript.
    return (
        f"{root}/getArquivo.do"
        f"?cdAcordao={cd_acordao}&cdForo={cd_foro or '0'}&casChecked=true"
    )


def _label_value(block: str, label: str) -> str:
    match = re.search(
        rf"<strong>\s*{re.escape(label)}\s*</strong>\s*([^<]*)",
        block,
        flags=re.I | re.S,
    )
    if match is None:
        return ""
    return _collapse(match.group(1))


def html_text(fragment: str) -> str:
    fragment = re.sub(r"<br\s*/?>", "\n", fragment, flags=re.I)
    text = html.unescape(_TAG.sub(" ", fragment))
    text = text.replace("\xa0", " ")
    text = _SPACE.sub(" ", text)
    return _BLANK_LINES.sub("\n", text).strip()


def _ementa(block: str) -> tuple[str, bool]:
    match = _EMENTA.search(block)
    if match is None:
        return "", False
    return html_text(match.group(1)), False


def _collapse(value: str) -> str:
    return _SPACE.sub(" ", html.unescape(value).replace("\xa0", " ")).strip()
