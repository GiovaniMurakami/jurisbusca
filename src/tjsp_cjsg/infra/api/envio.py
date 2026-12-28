"""O envio de uma mensagem: confirma o filtro, pesquisa sem o modelo ou pergunta ao agente, e grava a troca."""

from __future__ import annotations

from tjsp_cjsg.casos_de_uso.consulta.busca_real import eh_busca_real
from tjsp_cjsg.casos_de_uso.consulta.contexto import (
    _andamento,
    _anterior_ementa,
    _avisos,
    _consulta,
    _continuidade,
    _corte,
    _desfecho,
    anotar_desfecho,
    montar_desfecho,
)
from tjsp_cjsg.casos_de_uso.consulta.recorte import aplicar_recorte, recorte_informado
from tjsp_cjsg.composicao import casos
from tjsp_cjsg.dominio.entidade.linguagem import intencao, so_confirma
from tjsp_cjsg.infra.api.agente import com_tribunal, erro_publico, perguntar_ao_agente
from tjsp_cjsg.infra.api.andamento import registrar_etapa
from tjsp_cjsg.infra.api.filtro import (
    cartao_do_filtro,
    completar_leitura,
    dos_filtros,
    filtros_gravados,
    so_classe,
    tem_busca,
)
from tjsp_cjsg.infra.api.fio import data_de_hoje, filtros_da_corte, filtros_do_fio, ler_pergunta, pedido_com_recorte
from tjsp_cjsg.infra.api.http import MAX_DOCUMENTO, MAX_PERGUNTA, responder, tribunal_informado
from tjsp_cjsg.infra.api.leitura import buscar_leitura


def enviar(email: str, conversation_id: str, body: dict) -> dict:
    casos.exigir_termos().executar(email)
    pergunta = str(body.get("pergunta") or "").strip()
    documento = str(body.get("documento") or "").strip()
    tribunal = tribunal_informado(body.get("tribunal"))
    if len(pergunta) > MAX_PERGUNTA:
        raise ValueError("A pergunta passou de 2000 caracteres.")
    if len(documento) > MAX_DOCUMENTO:
        raise ValueError("O texto do arquivo passou de 12000 caracteres.")
    if not pergunta and not documento:
        raise ValueError("Escreva a pergunta ou envie um arquivo com texto.")
    casos.exigir_mensagem().executar(email)
    if documento:
        casos.exigir_recurso().executar(email, "peticao")
    filtros, seguinte, fio, corte_anterior = filtros_do_fio(email, conversation_id)
    corte = tribunal or "TJSP"
    mudou_corte = bool(corte_anterior) and corte_anterior != corte
    if mudou_corte:
        casos.trocar_sessao_do_agente().executar(email, conversation_id)
        filtros = filtros_da_corte(filtros, corte)
    sessao = casos.sessao_do_agente().executar(email, conversation_id)
    token_continuidade = _continuidade.set(seguinte)
    token_anterior = _anterior_ementa.set(filtros.get("ementa", ""))
    token_avisos = _avisos.set(())
    token_corte = _corte.set(corte)
    pedido_recorte = None if documento else recorte_informado(body.get("recorte"))
    pedido = pedido_com_recorte(filtros, pergunta, fio)
    etapa = casos.buscar_conversa().etapa(email, conversation_id)
    if mudou_corte:
        etapa = "filtro"
    if pedido_recorte is not None:
        leitura = aplicar_recorte(pedido_recorte, filtros)
        modo = "pesquisa" if tem_busca(leitura) else "filtro"
    else:
        leitura = None if documento else ler_pergunta(pergunta, filtros, corte)
        modo = "modelo" if documento else intencao(pergunta, filtros, etapa, data_de_hoje())
    if mudou_corte and modo == "pesquisa" and not so_confirma(pergunta) and pedido_recorte is None:
        modo = "filtro"
    if (
        modo == "pesquisa"
        and etapa == "filtro"
        and not filtros.get("ementa")
        and not so_confirma(pergunta)
        and so_classe(pergunta, corte)
    ):
        modo = "filtro"
    _consulta.set({})
    token_desfecho = _desfecho.set(None)
    token_andamento = _andamento.set(conversation_id)
    registrar_etapa("Pedido recebido", reiniciar=True, envio=str(body.get("andamento") or "")[:40])
    try:
        return _enviar_mensagem(
            email,
            conversation_id,
            pergunta,
            documento,
            corte,
            sessao,
            leitura,
            pedido,
            filtros,
            modo,
            etapa,
            mudou_corte=mudou_corte,
        )
    finally:
        _continuidade.reset(token_continuidade)
        _anterior_ementa.reset(token_anterior)
        _avisos.reset(token_avisos)
        _corte.reset(token_corte)
        _desfecho.reset(token_desfecho)
        _andamento.reset(token_andamento)


def _enviar_mensagem(
    email: str,
    conversation_id: str,
    pergunta: str,
    documento: str,
    tribunal: str,
    sessao: str,
    leitura: dict[str, str] | None,
    pedido: str,
    filtros: dict[str, str],
    modo: str,
    etapa: str,
    mudou_corte: bool = False,
) -> dict:
    if modo == "pesquisa":
        efetiva = dos_filtros(filtros) if so_confirma(pergunta) else leitura
        if efetiva and tem_busca(efetiva):
            resposta = buscar_leitura(efetiva, tribunal)
            return _gravar_troca(
                email,
                conversation_id,
                pergunta,
                resposta,
                documento=documento,
                tribunal=tribunal,
                filtros=_consulta.get() or filtros_gravados(efetiva, filtros),
                etapa="pesquisa",
            )
        modo = "modelo" if etapa == "pesquisa" else "filtro"
    if modo == "filtro":
        leitura_card = leitura or completar_leitura(pergunta, filtros, tribunal or "TJSP")
        filtros_card = filtros_gravados(leitura_card, filtros)
        anotar_desfecho(tribunal, "filtro", classe=filtros_card.get("classe", ""))
        return _gravar_troca(
            email,
            conversation_id,
            pergunta,
            cartao_do_filtro(filtros_card, tribunal, troca=mudou_corte),
            documento=documento,
            tribunal=tribunal,
            filtros=filtros_card,
            etapa="filtro",
        )
    try:
        resposta = perguntar_ao_agente(com_tribunal(pedido, tribunal), sessao, documento)
    except Exception as exc:
        if "longa demais" not in erro_publico(exc):
            casos.registrar_mensagem().falhou(email, tribunal, "agente")
            raise
        casos.trocar_sessao_do_agente().executar(email, conversation_id)
        sessao = casos.sessao_do_agente().executar(email, conversation_id)
        try:
            resposta = perguntar_ao_agente(com_tribunal(pedido, tribunal), sessao, documento)
        except Exception as segunda:
            if "longa demais" in erro_publico(segunda):
                casos.trocar_sessao_do_agente().executar(email, conversation_id)
            casos.registrar_mensagem().falhou(email, tribunal, "longa" if "longa demais" in erro_publico(segunda) else "agente")
            raise segunda
    return _gravar_troca(
        email,
        conversation_id,
        pergunta,
        resposta,
        documento=documento,
        tribunal=tribunal,
        filtros=_consulta.get(),
        etapa="pesquisa" if _consulta.get() else "",
    )


def _gravar_troca(
    email: str,
    conversation_id: str,
    pergunta: str,
    resposta: str,
    *,
    documento: str,
    tribunal: str,
    filtros: dict | None,
    etapa: str,
) -> dict:
    busca = _desfecho.get() or montar_desfecho(tribunal, "conversa")
    consumiu = eh_busca_real(busca)
    saved = casos.registrar_troca().executar(
        email,
        conversation_id,
        pergunta,
        resposta,
        anexo=bool(documento),
        tribunal=tribunal,
        filtros=filtros,
        etapa=etapa,
    )
    if consumiu:
        casos.registrar_mensagem().executar(email, busca=busca)
    return responder(200, {**saved, "consumiuBusca": consumiu})
