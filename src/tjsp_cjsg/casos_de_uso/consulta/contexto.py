"""Estado da consulta em curso, compartilhado pela função e pela montagem da resposta."""

from __future__ import annotations

from contextvars import ContextVar

from tjsp_cjsg.dominio.entidade.corte import TRTS

_consulta: ContextVar[dict] = ContextVar("consulta", default={})
_continuidade: ContextVar[bool] = ContextVar("continuidade", default=False)
_anterior_ementa: ContextVar[str] = ContextVar("anterior_ementa", default="")
_avisos: ContextVar[tuple[str, ...]] = ContextVar("avisos", default=())
_corte: ContextVar[str] = ContextVar("corte", default="")
# A conversa cujo andamento a página acompanha enquanto a consulta roda.
_andamento: ContextVar[str | None] = ContextVar("andamento", default=None)
# As decisões da última consulta, para a interface do MCP desenhar os cartões.
_estruturado: ContextVar[dict | None] = ContextVar("estruturado", default=None)
# O desfecho da busca desta mensagem (tribunal, ramo, status e eventual tipo de erro), para o painel.
_desfecho: ContextVar[dict | None] = ContextVar("desfecho", default=None)

# O TJDFT publica a data do julgamento como um dia. Um intervalo não entra.
_SO_DIA = {"TJDFT"}
_JUNTADA = {"TJES", *TRTS}


FILTROS = (
    "ementa",
    "livre",
    "classe_nome",
    "classe",
    "processo",
    "assunto",
    "orgao_julgador",
    "comarca",
    "inicio",
    "fim",
    "tipo",
    "excluir_classe",
)


def anotar_filtros(bruto: dict) -> None:
    """Guarda os filtros da ferramenta desta chamada, para o recorte seguinte."""
    _consulta.set(limpar_filtros(bruto))


def montar_desfecho(
    tribunal: str,
    status: str,
    *,
    total: int | None = None,
    erro: str = "",
    classe: str = "",
    ampla: bool = False,
) -> dict:
    corte = (tribunal or "TJSP").strip().upper()[:16]
    dados: dict = {
        "tribunal": corte,
        "ramo": "trabalhista" if corte in TRTS else "estadual",
        "status": status,
    }
    if total is not None:
        dados["total"] = int(total)
    if erro:
        dados["erro"] = erro[:40]
    if classe.strip():
        dados["classe"] = classe.strip()[:80]
    if ampla:
        dados["ampla"] = True
    return dados


def anotar_desfecho(
    tribunal: str,
    status: str,
    *,
    total: int | None = None,
    erro: str = "",
    classe: str = "",
    ampla: bool = False,
) -> None:
    _desfecho.set(montar_desfecho(tribunal, status, total=total, erro=erro, classe=classe, ampla=ampla))


def limpar_filtros(bruto: dict) -> dict[str, str]:
    if not isinstance(bruto, dict):
        return {}
    limpo: dict[str, str] = {}
    for chave in FILTROS:
        valor = bruto.get(chave)
        if isinstance(valor, (dict, list)) or valor is None:
            continue
        texto = str(valor).strip()
        if texto:
            limpo[chave] = texto[:500]
    nome = limpo.pop("classe_nome", "")
    if nome:
        limpo["classe"] = nome
    return limpo
