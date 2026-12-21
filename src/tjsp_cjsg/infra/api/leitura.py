"""A pesquisa que a própria função faz, sem o modelo, e a volta para a primeira página com decisões."""

from __future__ import annotations

import re
import unicodedata

from tjsp_cjsg.casos_de_uso.consulta.contexto import _JUNTADA, _SO_DIA, _avisos, _consulta, anotar_desfecho, anotar_filtros
from tjsp_cjsg.casos_de_uso.consulta.resposta import _milhar, _texto_da_consulta, incluir_ementas
from tjsp_cjsg.dominio.erros import SearchError
from tjsp_cjsg.infra.api.andamento import registrar_etapa
from tjsp_cjsg.infra.busca.classes_da_corte import classe_filtra
from tjsp_cjsg.infra.busca.pesquisa import SearchParams, search
from tjsp_cjsg.infra.busca.sinal import tipo_da_falha


def buscar_leitura(leitura: dict[str, str], tribunal: str) -> str:
    pedida = leitura
    leitura, avisos = _ajuste_da_corte(leitura, tribunal)
    _avisos.set(tuple(avisos))
    excluir = leitura.get("excluir_classe", "")
    classe = "" if "excluir_classe" in leitura else leitura.get("classe", "")
    pagina = leitura.get("pagina") or "1"
    pedido = SearchParams(
        ementa=leitura.get("ementa", ""),
        livre=leitura.get("livre", ""),
        processo=leitura.get("processo", ""),
        classe=classe,
        inicio=leitura.get("inicio", ""),
        fim=leitura.get("fim", ""),
        pagina=int(pagina) if str(pagina).isdigit() else 1,
        tribunal=tribunal,
    )
    registrar_etapa(_consultando(tribunal, pedido.pagina))
    try:
        consulta = _buscar_sem_classe(pedido, excluir) if excluir else search(pedido)
    except SearchError as exc:
        anotar_desfecho(tribunal, "erro", erro=tipo_da_falha(str(exc)), classe=pedida.get("classe", ""))
        registrar_etapa("O tribunal não respondeu à consulta")
        return str(exc)
    total = consulta.get("total")
    tem_decisao = bool(consulta.get("decisoes")) or (isinstance(total, int) and total > 0)
    anotar_desfecho(
        tribunal,
        "ok" if tem_decisao else "vazia",
        total=int(total) if isinstance(total, int) else len(consulta.get("decisoes") or []),
        classe=pedida.get("classe", ""),
        ampla=bool(consulta.get("busca_ampla")),
    )
    registrar_etapa(_respondeu(consulta))
    anotar_filtros(consulta.get("filtros") or {})
    _guardar_tema_e_classe(pedida, tribunal)
    return resposta_lida(consulta, leitura)


def _guardar_tema_e_classe(pedida: dict[str, str], tribunal: str) -> None:
    """Fora do TJSP a classe foi na ementa. O fio guarda tema e classe separados, para o recorte seguinte não repetir a classe."""
    classe = pedida.get("classe") or ""
    if not classe or classe_filtra(classe, tribunal):
        return
    filtros = {**_consulta.get(), "ementa": pedida.get("ementa") or "", "classe": classe}
    _consulta.set({chave: valor for chave, valor in filtros.items() if valor})


def _consultando(tribunal: str, pagina: int) -> str:
    texto = f"Consultando o {tribunal or 'TJSP'}"
    return f"{texto}, página {pagina}" if pagina > 1 else texto


def _respondeu(consulta: dict) -> str:
    total = consulta.get("total")
    decisoes = len(consulta.get("decisoes") or [])
    if not isinstance(total, int) or total <= 0:
        return "O tribunal respondeu sem julgados"
    return f"O tribunal respondeu: {_milhar(total)} julgados, {decisoes} nesta página"


def _buscar_sem_classe(pedido: SearchParams, excluir: str) -> dict:
    """O e-SAJ inclui uma classe. A amostra é que deixa a classe citada de fora."""
    consulta: dict = {}
    escolhidas: list[dict] = []
    for pagina in (1, 2, 3):
        if pagina > 1:
            registrar_etapa(f"Lendo a página {pagina} para deixar de fora {excluir}")
        consulta = search(
            SearchParams(
                ementa=pedido.ementa,
                livre=pedido.livre,
                processo=pedido.processo,
                inicio=pedido.inicio,
                fim=pedido.fim,
                tribunal=pedido.tribunal,
                pagina=pagina,
            ),
            teto=20,
        )
        for item in consulta.get("decisoes") or []:
            if _classe_excluida(str(item.get("classe") or ""), excluir):
                continue
            escolhidas.append(item)
            if len(escolhidas) == 20:
                break
        if len(escolhidas) == 20:
            break
        total = consulta.get("total")
        if not isinstance(total, int) or pagina * 20 >= total or not consulta.get("decisoes"):
            break
    consulta = dict(consulta)
    consulta["decisoes"] = escolhidas
    filtros = {chave: valor for chave, valor in (consulta.get("filtros") or {}).items() if chave not in {"classe", "classe_nome"}}
    filtros["excluir_classe"] = excluir
    consulta["filtros"] = filtros
    return consulta


def _classe_excluida(achada: str, nome: str) -> bool:
    encontrada = sem_acento(achada)
    fora = sem_acento(nome)
    return bool(encontrada) and (encontrada == fora or fora in encontrada)


def sem_acento(texto: str) -> str:
    normal = unicodedata.normalize("NFKD", texto)
    return "".join(char for char in normal if not unicodedata.combining(char)).casefold()


def _ajuste_da_corte(leitura: dict[str, str], tribunal: str) -> tuple[dict[str, str], list[str]]:
    """No TJDFT um intervalo não entra. No TRT e no TJES a data é a de juntada."""
    avisos: list[str] = []
    if tribunal != "TJSP" and leitura.get("classe") and not classe_filtra(leitura["classe"], tribunal):
        classe = leitura["classe"]
        ementa = leitura.get("ementa") or ""
        leitura = {chave: valor for chave, valor in leitura.items() if chave not in {"classe", "excluir_classe"}}
        if sem_acento(classe) not in sem_acento(ementa):
            leitura = {**leitura, "ementa": f"{ementa} {classe}".strip()}
        avisos.append("Nesta corte a classe entra como termo, junto do tema.")
    elif tribunal != "TJSP" and leitura.get("excluir_classe"):
        classe = leitura["excluir_classe"]
        leitura = {chave: valor for chave, valor in leitura.items() if chave != "excluir_classe"}
        if not leitura.get("ementa"):
            leitura = {**leitura, "ementa": classe}
        avisos.append("Nesta corte a classe entra como termo, não como filtro.")
    if tribunal in _SO_DIA and leitura.get("inicio") and leitura.get("inicio") != leitura.get("fim"):
        leitura = {**leitura, "inicio": "", "fim": ""}
        avisos.append("Nesta corte a leitura não envia o período.")
    if tribunal in _JUNTADA:
        avisos.append("A data é a de juntada.")
    return leitura, avisos


def resposta_lida(consulta: dict, leitura: dict[str, str]) -> str:
    frase = _frase_da_leitura(leitura)
    decisoes = list(consulta.get("decisoes") or [])
    if not decisoes:
        aviso = " ".join(_avisos.get())
        if leitura.get("excluir_classe"):
            return (
                f"{frase} Nas páginas lidas, as decisões eram dessa classe. "
                "Dá para pedir outra classe ou qualquer classe. "
                f"{aviso}"
            ).strip()
        total = consulta.get("total")
        if isinstance(total, int) and total > 0:
            julgados = "julgado" if total == 1 else "julgados"
            vazio = (
                f"A consulta encontrou {_milhar(total)} {julgados}. "
                "Nenhuma ementa desta página repete os termos da busca. "
                "Dá para usar um termo mais específico."
            )
        else:
            vazio = (
                "A consulta não encontrou julgados com esses filtros. "
                "Dá para ampliar o período, pedir qualquer classe ou usar um termo mais curto."
            )
        return f"{frase} {vazio} {aviso}".strip()
    corpo = _texto_da_consulta(consulta)
    if leitura.get("sem_data"):
        corpo = f"Sem filtro de data. {corpo}"
    return incluir_ementas(
        corpo,
        decisoes,
        total=consulta.get("total") if isinstance(consulta.get("total"), int) else None,
        ampla=bool(consulta.get("busca_ampla")),
        filtros=consulta.get("filtros") or {},
    )


def _frase_da_leitura(leitura: dict[str, str]) -> str:
    partes: list[str] = []
    if leitura.get("ementa"):
        partes.append(f"o termo é {leitura['ementa']}")
    if leitura.get("livre"):
        partes.append(f"a expressão é {leitura['livre']}")
    if leitura.get("classe"):
        partes.append(f"a classe é {leitura['classe']}")
    if leitura.get("excluir_classe"):
        partes.append(f"a amostra deixa de fora a classe {leitura['excluir_classe']}")
    elif "excluir_classe" in leitura:
        partes.append("sem filtro de classe")
    if leitura.get("processo"):
        partes.append(f"o processo é {leitura['processo']}")
    if leitura.get("inicio") and leitura.get("fim"):
        partes.append(f"o julgamento vai de {leitura['inicio']} a {leitura['fim']}")
    elif leitura.get("sem_data"):
        partes.append("sem filtro de data")
    if not partes:
        return ""
    frase = " e ".join(partes)
    return f"{frase[0].upper()}{frase[1:]}."


_OUTRA_PAGINA = re.compile(
    r"\b(?:proxim[ao] pagin\w*|pagina\s*[123]|outra pagina|mais uma pagina)\b"
)


def primeira_pagina(pergunta: str, consulta: dict) -> dict:
    """Uma página vazia, ou uma página que a pessoa não pediu, volta para a primeira com decisão."""
    filtros = consulta.get("filtros") if isinstance(consulta.get("filtros"), dict) else {}
    try:
        pagina = int(filtros.get("pagina") or 1)
    except (TypeError, ValueError):
        pagina = 1
    if pagina <= 1:
        return consulta
    vazia = not consulta.get("decisoes")
    total = consulta.get("total")
    if _pediu_outra_pagina(pergunta) and not vazia:
        return consulta
    if not isinstance(total, int) or total <= 0:
        return consulta
    registrar_etapa("Voltando à primeira página com decisões")
    try:
        nova = search(_params_da_primeira(filtros))
    except SearchError:
        return consulta
    decisoes = list(nova.get("decisoes") or [])
    return {
        "decisoes": decisoes,
        "total": nova.get("total") if isinstance(nova.get("total"), int) else total,
        "mostradas": len(decisoes),
        "filtros": nova.get("filtros") if isinstance(nova.get("filtros"), dict) else filtros,
        "busca_ampla": bool(nova.get("busca_ampla")),
    }


def _pediu_outra_pagina(pergunta: str) -> bool:
    trecho = pergunta.strip().split("\n\n")[-1]
    return bool(_OUTRA_PAGINA.search(sem_acento(trecho)))


def _params_da_primeira(filtros: dict) -> SearchParams:
    return SearchParams(
        ementa=str(filtros.get("ementa") or ""),
        livre=str(filtros.get("livre") or ""),
        processo=str(filtros.get("processo") or ""),
        classe=str(filtros.get("classe_nome") or filtros.get("classe") or ""),
        assunto=str(filtros.get("assunto") or ""),
        orgao_julgador=str(filtros.get("orgao_julgador") or ""),
        comarca=str(filtros.get("comarca") or ""),
        inicio=str(filtros.get("inicio") or ""),
        fim=str(filtros.get("fim") or ""),
        tipo=str(filtros.get("tipo") or "A"),
        pagina=1,
        tribunal=str(filtros.get("tribunal") or ""),
    )
