"""O filtro gravado na conversa e o cartão que o confirma antes da primeira pesquisa."""

from __future__ import annotations

from tjsp_cjsg.casos_de_uso.consulta.contexto import _JUNTADA, _SO_DIA
from tjsp_cjsg.dominio.entidade.linguagem import tema_dito
from tjsp_cjsg.infra.api.fio import data_de_hoje, nome_de_classe
from tjsp_cjsg.infra.busca.classes_da_corte import classe_filtra


_CAMPOS_FILTRO = ("ementa", "livre", "processo", "classe", "excluir_classe", "inicio", "fim")


def dos_filtros(filtros: dict[str, str]) -> dict[str, str]:
    pedido = {chave: filtros.get(chave, "") for chave in _CAMPOS_FILTRO if chave != "excluir_classe"}
    if filtros.get("excluir_classe"):
        pedido["excluir_classe"] = filtros["excluir_classe"]
        pedido["classe"] = ""
    return pedido


def tem_busca(leitura: dict[str, str]) -> bool:
    return any(leitura.get(chave) for chave in ("ementa", "livre", "processo", "classe", "inicio"))


def so_classe(pergunta: str, tribunal: str = "TJSP") -> bool:
    dito = tema_dito(pergunta, data_de_hoje())
    return bool(dito) and bool(nome_de_classe(dito, tribunal))


def completar_leitura(pergunta: str, filtros: dict[str, str], tribunal: str = "") -> dict[str, str] | None:
    dito = tema_dito(pergunta, data_de_hoje())
    if not dito:
        return None
    classe = nome_de_classe(dito, tribunal or "TJSP")
    if classe:
        return dos_filtros({**filtros, "classe": classe, "excluir_classe": ""})
    return dos_filtros({**filtros, "ementa": dito})


def filtros_gravados(leitura: dict[str, str] | None, anterior: dict[str, str]) -> dict[str, str]:
    if not leitura:
        return {chave: valor for chave, valor in anterior.items() if chave in _CAMPOS_FILTRO and valor}
    novo = {chave: valor for chave, valor in anterior.items() if chave in _CAMPOS_FILTRO and valor}
    for chave in _CAMPOS_FILTRO:
        if chave not in leitura:
            continue
        valor = str(leitura.get(chave) or "").strip()
        if valor:
            novo[chave] = valor
        else:
            novo.pop(chave, None)
    if leitura.get("sem_data"):
        novo.pop("inicio", None)
        novo.pop("fim", None)
    if leitura.get("tema"):
        novo.pop("classe", None)
        novo.pop("excluir_classe", None)
    return novo


def cartao_do_filtro(filtros: dict[str, str], tribunal: str, troca: bool = False) -> str:
    corte = tribunal or "TJSP"
    tema = filtros.get("ementa") or "ainda sem tema"
    if filtros.get("inicio") and filtros.get("fim"):
        quando = f"de {filtros['inicio']} a {filtros['fim']}"
    else:
        quando = "sem período"
    if filtros.get("excluir_classe"):
        classe = f"sem a classe {filtros['excluir_classe']}"
    elif filtros.get("classe"):
        classe = filtros["classe"]
    else:
        classe = "sem classe"
    linhas = [f"Filtro até aqui: {corte}. Tema: {tema}. Período: {quando}."]
    if corte == "TJSP" or filtros.get("classe"):
        linhas[0] = f"Filtro até aqui: {corte}. Tema: {tema}. Período: {quando}. Classe: {classe}."
    if troca:
        linhas.insert(0, f"A consulta passa a ser no {corte}.")
    if filtros.get("classe") and not classe_filtra(filtros["classe"], corte):
        linhas.append("Nesta corte a classe entra como termo, junto do tema.")
    if corte in _SO_DIA:
        linhas.append("Nesta corte a leitura só envia um dia, não um intervalo.")
    elif corte in _JUNTADA and filtros.get("inicio"):
        linhas.append("A data é a de juntada.")
    abertos = []
    if not filtros.get("ementa"):
        abertos.append("o tema, em poucas palavras")
    if corte in _SO_DIA and not (filtros.get("inicio") and filtros.get("inicio") == filtros.get("fim")):
        abertos.append("um dia")
    elif corte not in _SO_DIA and not (filtros.get("inicio") and filtros.get("fim")):
        abertos.append("o período")
    if corte == "TJSP" and not filtros.get("classe") and not filtros.get("excluir_classe"):
        abertos.append("a classe")
    if filtros.get("ementa"):
        abertos.append("uma expressão mais estreita")
    if abertos:
        linhas.append(f"Dá para especificar {_e(abertos)}.")
    if tem_busca(filtros):
        linhas.append("Pode pesquisar assim, ou ajustar o filtro.")
    else:
        linhas.append("Quando o tema estiver definido, é só dizer para pesquisar.")
    return "\n\n".join(linhas)


def _e(itens: list[str]) -> str:
    if len(itens) == 1:
        return itens[0]
    return ", ".join(itens[:-1]) + " e " + itens[-1]
