"""Entrada HTTP da página. Encaminha a pergunta ao harness e guarda a conta."""

from __future__ import annotations

import base64
import json
import os
import re
import unicodedata
import uuid
from contextvars import ContextVar
from datetime import datetime
from zoneinfo import ZoneInfo

from tjsp_cjsg.composicao import casos
from tjsp_cjsg.dominio.entidade.linguagem import ementa_do_fio, entender, intencao, so_confirma, tema_dito
from tjsp_cjsg.dominio.entidade.ferramenta import instrucao_da_corte
from tjsp_cjsg.helpers.seguranca import (
    MAX_CORPO,
    LimiteExcedido,
    cabecalhos,
    identidades,
    origem_permitida,
    regra,
    reservar,
    sanitizar,
)
from tjsp_cjsg.dominio.entidade.corte import codigo_tribunal, tribunais_aceitos
from tjsp_cjsg.casos_de_uso.conta.cookie import clear_cookie, cookie_header, read_cookie
from tjsp_cjsg.casos_de_uso.consulta.contexto import (
    _JUNTADA,
    _SO_DIA,
    _andamento,
    _anterior_ementa,
    _avisos,
    _consulta,
    _continuidade,
    _corte,
    _estruturado,
)
from tjsp_cjsg.casos_de_uso.consulta.recorte import aplicar_recorte, recorte_informado
from tjsp_cjsg.casos_de_uso.consulta.resposta import (
    _FECHAMENTO,
    _estouro,
    _limite_de_geracao,
    _milhar,
    _texto_da_consulta,
    estrutura_da_consulta,
    incluir_ementas,
)
from tjsp_cjsg.dominio.erros import AuthError, SearchError
from tjsp_cjsg.infra.busca.classes import resolve_classe
from tjsp_cjsg.infra.busca.pesquisa import SearchParams, search

_MAX_PERGUNTA = 2000
_MAX_DOCUMENTO = 12000
_MIN_SESSAO = 33
_anotacoes: ContextVar[dict[str, str]] = ContextVar("anotacoes", default={})
_FILTROS = (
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


def handler(event, context):
    pedido = event.get("requestContext", {}).get("requestId") or uuid.uuid4()
    token = _anotacoes.set({"x-request-id": str(pedido)})
    try:
        return _tratar(event)
    finally:
        _anotacoes.reset(token)


def _tratar(event: dict) -> dict:
    method = event.get("requestContext", {}).get("http", {}).get("method", "POST")
    path = _path(event)
    if not origem_permitida(_header(event, "origin")) and path != "/mcp" and not _oauth(path):
        return _http(403, {"erro": "Origem não permitida."})
    if len(_corpo(event)) > MAX_CORPO:
        return _http(413, {"erro": "O pedido passou do tamanho permitido."})
    if method == "OPTIONS":
        if path == "/mcp":
            resposta = _http(204, "")
            resposta["headers"].update(_cors_mcp())
            return resposta
        return _http(204, "")
    if path == "/stripe/webhook" and method == "POST":
        return _webhook(event)
    try:
        if _oauth(path):
            _anotar(_reservar(event, {}, method, path))
            from tjsp_cjsg.infra.mcp.oauth import atender as atender_oauth

            return atender_oauth(event, method, path)
        body = _json(event)
        _anotar(_reservar(event, body, method, path))
        if path in {"", "/"} and method == "POST":
            return _legacy(event)
        if path == "/mcp":
            return _mcp(event, method)
        return _route(event, method, path, body)
    except LimiteExcedido as exc:
        _anotar(exc.cabecalhos)
        return _http(429, {"erro": str(exc)})
    except AuthError as exc:
        return _http(exc.status, {"erro": str(exc)})
    except ValueError as exc:
        return _http(400, {"erro": str(exc)})
    except Exception as exc:
        return _http(502, {"erro": erro_publico(exc)})


def _reservar(event: dict, body: dict, method: str, path: str) -> dict[str, str]:
    escolhida = regra(method, path)
    if escolhida is None:
        return {}
    bucket, _ = escolhida
    email = casos.identificar_sessao().executar(read_cookie(event))
    return reservar(bucket, identidades(event, body, email))


def _anotar(extras: dict[str, str]) -> None:
    if not extras:
        return
    atual = dict(_anotacoes.get())
    atual.update(extras)
    _anotacoes.set(atual)


def _legacy(event) -> dict:
    email = casos.identificar_sessao().executar(read_cookie(event))
    if email is None:
        return _http(401, {"erro": "Entre para continuar."})
    try:
        casos.exigir_termos().executar(email)
        casos.exigir_mensagem().executar(email)
        pergunta, documento, sessao, tribunal = parse_body(event)
        _estruturado.set(None)
        resposta = _perguntar(com_tribunal(pergunta, tribunal), sessao, documento)
        casos.registrar_mensagem().executar(email)
    except AuthError as exc:
        return _http(exc.status, {"erro": str(exc)})
    except ValueError as exc:
        return _http(400, {"erro": str(exc)})
    except Exception as exc:
        return _http(502, {"erro": erro_publico(exc)})
    corpo = {"resposta": resposta, "sessao": sessao}
    if _estruturado.get():
        corpo["estruturado"] = _estruturado.get()
    return _http(200, corpo)


def _mcp(event: dict, method: str) -> dict:
    from tjsp_cjsg.infra.mcp.remoto import atender

    status, body, extra = atender(event, method, email_de=_email_do_acesso, chamar=_chamar_mcp)
    resposta = _http(status, body)
    resposta["headers"].update(extra)
    resposta["headers"].update(_cors_mcp())
    return resposta


def _cors_mcp() -> dict[str, str]:
    return {
        "access-control-allow-origin": "*",
        "access-control-allow-methods": "POST, DELETE, OPTIONS",
        "access-control-allow-headers": "content-type, authorization, mcp-session-id, accept",
        "access-control-expose-headers": "mcp-session-id",
    }


def _email_do_acesso(token: str) -> str | None:
    if not token:
        return None
    return casos.identificar_sessao().executar(token) or casos.identificar_conexao().executar(token)


def _chamar_mcp(email: str, pergunta: str, documento: str, tribunal: str, sessao: str) -> tuple[str, bool, dict | None]:
    try:
        corte = tribunal_informado(tribunal) if str(tribunal).strip() else ""
        casos.exigir_termos().executar(email)
        casos.exigir_mensagem().executar(email)
        _estruturado.set(None)
        resposta = _perguntar(com_tribunal(pergunta, corte), sessao, documento)
        casos.registrar_mensagem().executar(email)
    except AuthError as exc:
        return str(exc), True, None
    except ValueError as exc:
        return str(exc), True, None
    except Exception as exc:
        return erro_publico(exc), True, None
    return resposta, False, _estruturado.get()


def _route(event: dict, method: str, path: str, body: dict) -> dict:
    secure = os.environ.get("COOKIE_SECURE", "true") != "false"
    if path == "/signup" and method == "POST":
        if os.environ.get("CADASTRO_ABERTO", "true") == "false":
            return _http(403, {"erro": "O cadastro está fechado no momento."})
        email = str(body.get("email") or "").strip().lower()
        casos.cadastrar_conta().executar(email, str(body.get("password") or ""), body.get("aceite") is True)
        return _http(201, {"email": email, "confirmacao": "enviada"})
    if path == "/confirmar" and method == "POST":
        email, token = casos.confirmar_email().executar(str(body.get("token") or ""))
        return _http(200, {"email": email, "termos": casos.ler_termos().executar(email)}, [cookie_header(token, secure=secure)])
    if path == "/email/reenviar" and method == "POST":
        casos.reenviar_confirmacao().executar(str(body.get("email") or ""))
        return _http(200, {"enviado": True})
    if path == "/senha/esqueci" and method == "POST":
        casos.pedir_redefinicao().executar(str(body.get("email") or ""))
        return _http(200, {"enviado": True})
    if path == "/senha/redefinir" and method == "POST":
        email, token = casos.redefinir_senha().executar(str(body.get("token") or ""), str(body.get("password") or ""))
        return _http(200, {"email": email, "termos": casos.ler_termos().executar(email)}, [cookie_header(token, secure=secure)])
    if path == "/login" and method == "POST":
        email = str(body.get("email") or "").strip().lower()
        token = casos.entrar().executar(email, str(body.get("password") or ""))
        return _http(200, {"email": email, "termos": casos.ler_termos().executar(email)}, [cookie_header(token, secure=secure)])
    if path == "/logout" and method == "POST":
        casos.sair().executar(read_cookie(event))
        return _http(204, "", [clear_cookie(secure=secure)])
    if path == "/planos" and method == "GET":
        return _http(200, {"planos": casos.listar_planos().executar()})
    if path == "/termos" and method == "GET":
        return _http(200, casos.ler_termos().publico())
    share_token = _share_path(path)
    if share_token and method == "GET":
        return _http(200, casos.ler_compartilhamento().executar(share_token))
    email = casos.identificar_sessao().executar(read_cookie(event))
    if email is None:
        raise AuthError("Entre para continuar.", 401)
    if path == "/me" and method == "GET":
        return _http(
            200,
            {
                "email": email,
                "assinatura": casos.resumir_assinatura().executar(email),
                "termos": casos.ler_termos().executar(email),
            },
        )
    if path == "/conta/termos" and method == "POST":
        if body.get("aceite") is not True:
            raise AuthError("Aceite os termos e a política de privacidade para continuar.")
        casos.aceitar_termos().executar(email)
        return _http(204, "")
    if path == "/conta" and method == "DELETE":
        casos.apagar_conta().executar(email, str(body.get("password") or ""), read_cookie(event))
        return _http(204, "", [clear_cookie(secure=secure)])
    if path == "/assinatura/checkout" and method == "POST":
        casos.exigir_termos().executar(email)
        url = casos.abrir_checkout().executar(email, str(body.get("plano") or ""), str(body.get("retorno") or ""))
        return _http(200, {"url": url})
    if path == "/assinatura/renovacao" and method == "POST":
        if not isinstance(body.get("manter"), bool):
            raise ValueError("Diga se a renovação continua.")
        return _http(200, {"assinatura": casos.alterar_renovacao().executar(email, body["manter"])})
    if path == "/conversations" and method == "GET":
        return _http(200, {"conversas": casos.listar_conversas().executar(email)})
    if path == "/conversations/arquivadas" and method == "GET":
        return _http(200, {"conversas": casos.listar_conversas().executar(email, arquivadas=True)})
    if path == "/conversations" and method == "POST":
        casos.exigir_termos().executar(email)
        casos.exigir_mensagem().executar(email)
        return _http(201, casos.criar_conversa().executar(email))
    conversation_id, action = _conversation_path(path)
    if conversation_id and action == "arquivo" and method == "POST":
        if not isinstance(body.get("arquivada"), bool):
            raise ValueError("Diga se a conversa fica arquivada.")
        return _http(200, casos.arquivar_conversa().executar(email, conversation_id, body["arquivada"]))
    if conversation_id and action == "compartilhar" and method == "POST":
        return _http(200, {"token": casos.compartilhar_conversa().executar(email, conversation_id)})
    if conversation_id and action == "" and method == "GET":
        return _http(200, casos.buscar_conversa().executar(email, conversation_id))
    if conversation_id and action == "andamento" and method == "GET":
        envio = str((event.get("queryStringParameters") or {}).get("envio") or "")
        return _http(200, casos.ler_andamento().executar(email, conversation_id, envio))
    if conversation_id and action == "" and method == "DELETE":
        casos.apagar_conversa().executar(email, conversation_id)
        return _http(204, "")
    if conversation_id and action == "messages" and method == "POST":
        return _send(email, conversation_id, body)
    raise AuthError("Caminho não encontrado.", 404)


def _send(email: str, conversation_id: str, body: dict) -> dict:
    casos.exigir_termos().executar(email)
    pergunta = str(body.get("pergunta") or "").strip()
    documento = str(body.get("documento") or "").strip()
    tribunal = tribunal_informado(body.get("tribunal"))
    if len(pergunta) > _MAX_PERGUNTA:
        raise ValueError("A pergunta passou de 2000 caracteres.")
    if len(documento) > _MAX_DOCUMENTO:
        raise ValueError("O texto do arquivo passou de 12000 caracteres.")
    if not pergunta and not documento:
        raise ValueError("Escreva a pergunta ou envie um arquivo com texto.")
    casos.exigir_mensagem().executar(email)
    filtros, seguinte, fio, corte_anterior = _filtros_do_fio(email, conversation_id)
    corte = tribunal or "TJSP"
    mudou_corte = bool(corte_anterior) and corte_anterior != corte
    if mudou_corte:
        casos.trocar_sessao_do_agente().executar(email, conversation_id)
        filtros = _filtros_da_corte(filtros, corte)
    sessao = casos.sessao_do_agente().executar(email, conversation_id)
    token_continuidade = _continuidade.set(seguinte)
    token_anterior = _anterior_ementa.set(filtros.get("ementa", ""))
    token_avisos = _avisos.set(())
    token_corte = _corte.set(corte)
    pedido_recorte = None if documento else recorte_informado(body.get("recorte"))
    pedido = _recorte(filtros, pergunta, fio)
    etapa = casos.buscar_conversa().etapa(email, conversation_id)
    if mudou_corte:
        etapa = "filtro"
    if pedido_recorte is not None:
        leitura = aplicar_recorte(pedido_recorte, filtros)
        modo = "pesquisa" if _tem_busca(leitura) else "filtro"
    else:
        leitura = None if documento else _leitura(pergunta, filtros, corte)
        modo = "modelo" if documento else intencao(pergunta, filtros, etapa, _hoje_data())
    if mudou_corte and modo == "pesquisa" and not so_confirma(pergunta) and pedido_recorte is None:
        modo = "filtro"
    if (
        modo == "pesquisa"
        and etapa == "filtro"
        and not filtros.get("ementa")
        and not so_confirma(pergunta)
        and _so_classe(pergunta)
        and corte == "TJSP"
    ):
        modo = "filtro"
    _consulta.set({})
    token_andamento = _andamento.set(conversation_id)
    _etapa("Pedido recebido", reiniciar=True, envio=str(body.get("andamento") or "")[:40])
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
        _andamento.reset(token_andamento)


def _etapa(texto: str, *, reiniciar: bool = False, envio: str = "") -> None:
    """Grava uma etapa para a página. Uma falha aqui não interrompe a consulta."""
    conversa = _andamento.get()
    if not conversa:
        return
    try:
        casos.registrar_andamento().executar(conversa, texto, reiniciar=reiniciar, envio=envio)
    except Exception:
        return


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
        efetiva = _dos_filtros(filtros) if so_confirma(pergunta) else leitura
        if efetiva and _tem_busca(efetiva):
            resposta = _buscar_leitura(efetiva, tribunal)
            return _gravar_troca(
                email,
                conversation_id,
                pergunta,
                resposta,
                documento=documento,
                tribunal=tribunal,
                filtros=_consulta.get() or _filtros_gravados(efetiva, filtros),
                etapa="pesquisa",
            )
        modo = "modelo" if etapa == "pesquisa" else "filtro"
    if modo == "filtro":
        leitura_card = leitura or _completar_leitura(pergunta, filtros, tribunal or "TJSP")
        filtros_card = _filtros_gravados(leitura_card, filtros)
        return _gravar_troca(
            email,
            conversation_id,
            pergunta,
            _cartao(filtros_card, tribunal, troca=mudou_corte),
            documento=documento,
            tribunal=tribunal,
            filtros=filtros_card,
            etapa="filtro",
        )
    try:
        resposta = _perguntar(com_tribunal(pedido, tribunal), sessao, documento)
    except Exception as exc:
        if "longa demais" not in erro_publico(exc):
            raise
        casos.trocar_sessao_do_agente().executar(email, conversation_id)
        sessao = casos.sessao_do_agente().executar(email, conversation_id)
        try:
            resposta = _perguntar(com_tribunal(pedido, tribunal), sessao, documento)
        except Exception as segunda:
            if "longa demais" in erro_publico(segunda):
                casos.trocar_sessao_do_agente().executar(email, conversation_id)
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
    casos.registrar_mensagem().executar(email)
    return _http(200, saved)


_CAMPOS_FILTRO = ("ementa", "livre", "processo", "classe", "excluir_classe", "inicio", "fim")


def _dos_filtros(filtros: dict[str, str]) -> dict[str, str]:
    pedido = {chave: filtros.get(chave, "") for chave in _CAMPOS_FILTRO if chave != "excluir_classe"}
    if filtros.get("excluir_classe"):
        pedido["excluir_classe"] = filtros["excluir_classe"]
        pedido["classe"] = ""
    return pedido


def _tem_busca(leitura: dict[str, str]) -> bool:
    return any(leitura.get(chave) for chave in ("ementa", "livre", "processo", "classe", "inicio"))


def _so_classe(pergunta: str) -> bool:
    dito = tema_dito(pergunta, _hoje_data())
    return bool(dito) and bool(_nome_de_classe(dito))


def _completar_leitura(pergunta: str, filtros: dict[str, str], tribunal: str = "") -> dict[str, str] | None:
    dito = tema_dito(pergunta, _hoje_data())
    if not dito:
        return None
    classe = _nome_de_classe(dito) if (tribunal or "TJSP") == "TJSP" else ""
    if classe:
        return _dos_filtros({**filtros, "classe": classe, "excluir_classe": ""})
    return _dos_filtros({**filtros, "ementa": dito})


def _filtros_gravados(leitura: dict[str, str] | None, anterior: dict[str, str]) -> dict[str, str]:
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


def _cartao(filtros: dict[str, str], tribunal: str, troca: bool = False) -> str:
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
    if corte == "TJSP":
        linhas[0] = f"Filtro até aqui: {corte}. Tema: {tema}. Período: {quando}. Classe: {classe}."
    if troca:
        linhas.insert(0, f"A consulta passa a ser no {corte}.")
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
    if _tem_busca(filtros):
        linhas.append("Pode pesquisar assim, ou ajustar o filtro.")
    else:
        linhas.append("Quando o tema estiver definido, é só dizer para pesquisar.")
    return "\n\n".join(linhas)


def _e(itens: list[str]) -> str:
    if len(itens) == 1:
        return itens[0]
    return ", ".join(itens[:-1]) + " e " + itens[-1]


def _webhook(event: dict) -> dict:
    try:
        casos.receber_evento_stripe().executar(_corpo(event), _header(event, "stripe-signature"))
    except ValueError as exc:
        return _http(400, {"erro": str(exc)})
    except AuthError as exc:
        return _http(exc.status, {"erro": str(exc)})
    except Exception as exc:
        return _http(502, {"erro": erro_publico(exc)})
    return _http(200, {"recebido": True})


def parse_body(event: dict) -> tuple[str, str, str, str]:
    raw = event.get("body") or ""
    if event.get("isBase64Encoded") and raw:
        raw = base64.b64decode(raw).decode("utf-8")
    try:
        payload = json.loads(raw) if raw else {}
    except json.JSONDecodeError as exc:
        raise ValueError("O pedido não é um JSON válido.") from exc
    if not isinstance(payload, dict):
        raise ValueError("O pedido precisa ser um objeto.")
    payload = sanitizar(payload)
    pergunta = str(payload.get("pergunta") or "").strip()
    documento = str(payload.get("documento") or "").strip()
    if len(pergunta) > _MAX_PERGUNTA:
        raise ValueError("A pergunta passou de 2000 caracteres.")
    if len(documento) > _MAX_DOCUMENTO:
        raise ValueError("O texto do arquivo passou de 12000 caracteres.")
    if not pergunta and not documento:
        raise ValueError("Escreva a pergunta ou envie um arquivo com texto.")
    sessao = str(payload.get("sessao") or "").strip() or str(uuid.uuid4())
    if len(sessao) < _MIN_SESSAO:
        raise ValueError("A sessão precisa ter pelo menos 33 caracteres.")
    return pergunta, documento, sessao, tribunal_informado(payload.get("tribunal"))


def tribunal_informado(value: object) -> str:
    text = str(value or "").strip()
    if not text:
        return ""
    try:
        return codigo_tribunal(text)
    except KeyError as exc:
        raise ValueError(f"tribunal aceita {tribunais_aceitos()}.") from exc


def _hoje() -> str:
    return _hoje_data().strftime("%d/%m/%Y")


def _hoje_data():
    return datetime.now(ZoneInfo("America/Sao_Paulo")).date()


def _filtros_do_fio(email: str, conversation_id: str) -> tuple[dict[str, str], bool, str, str]:
    conversa = casos.buscar_conversa()
    filtros = conversa.filtros(email, conversation_id)
    hoje = _hoje_data()
    frases = []
    seguinte = False
    mensagens = conversa.executar(email, conversation_id)["mensagens"]
    corte_anterior = _corte_do_fio(mensagens)
    for mensagem in mensagens:
        if mensagem.get("papel") != "user":
            seguinte = True
            continue
        texto = str(mensagem.get("texto") or "")
        dito = tema_dito(texto, hoje)
        if dito and corte_anterior == "TJSP" and _nome_de_classe(dito):
            continue
        frases.append(texto)
    ementa = ementa_do_fio(frases, filtros.get("ementa", ""), hoje)
    if ementa:
        filtros = {**filtros, "ementa": ementa}
    return filtros, seguinte, _linhas_do_fio(mensagens), corte_anterior


def _corte_do_fio(mensagens: list[dict]) -> str:
    for mensagem in reversed(mensagens):
        if mensagem.get("papel") != "user":
            continue
        codigo = str(mensagem.get("tribunal") or "").strip()
        if not codigo:
            return "TJSP"
        try:
            return codigo_tribunal(codigo)
        except KeyError:
            return "TJSP"
    return ""


def _filtros_da_corte(filtros: dict[str, str], tribunal: str) -> dict[str, str]:
    if tribunal == "TJSP":
        return dict(filtros)
    return {
        chave: valor
        for chave, valor in filtros.items()
        if chave not in {"classe", "excluir_classe"}
    }


def _nome_de_classe(texto: str) -> str:
    try:
        _codigo, nome = resolve_classe(texto)
    except SearchError:
        return ""
    return nome


def _leitura(pergunta: str, filtros: dict[str, str], tribunal: str = "") -> dict[str, str] | None:
    leitura = entender(pergunta, filtros, _hoje_data())
    if leitura is None:
        return None
    if leitura.get("excluir_classe"):
        nome = _nome_de_classe(leitura["excluir_classe"]) if (tribunal or "TJSP") == "TJSP" else ""
        if nome:
            leitura["excluir_classe"] = nome
            leitura["classe"] = ""
        else:
            termo = leitura.pop("excluir_classe")
            base = leitura.get("ementa") or ""
            if not base:
                return None
            leitura["ementa"] = f"{base} NÃO {termo}"
            leitura["classe"] = ""
    leitura = _classe_no_lugar_do_tema(leitura, filtros, tribunal)
    if leitura and leitura.get("classe"):
        leitura.pop("excluir_classe", None)
    return leitura


def _classe_no_lugar_do_tema(
    leitura: dict[str, str],
    filtros: dict[str, str],
    tribunal: str = "",
) -> dict[str, str] | None:
    tema = leitura.get("tema") or ""
    if (tribunal or "TJSP") != "TJSP":
        leitura.pop("tema", None)
        leitura.pop("classe", None)
        leitura.pop("excluir_classe", None)
        return leitura
    if not tema or tema != leitura.get("ementa"):
        leitura.pop("tema", None)
        return leitura
    try:
        _codigo, nome = resolve_classe(tema)
    except SearchError:
        leitura.pop("tema", None)
        return leitura
    if not any((filtros.get("ementa"), filtros.get("livre"), filtros.get("processo"))):
        leitura["classe"] = nome
        leitura["ementa"] = ""
        leitura.pop("tema", None)
        return leitura
    leitura["classe"] = nome
    leitura["ementa"] = filtros.get("ementa", "")
    leitura["livre"] = filtros.get("livre", "")
    leitura["processo"] = filtros.get("processo", "")
    leitura.pop("tema", None)
    return leitura


def _buscar_leitura(leitura: dict[str, str], tribunal: str) -> str:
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
    _etapa(_consultando(tribunal, pedido.pagina))
    try:
        consulta = _buscar_sem_classe(pedido, excluir) if excluir else search(pedido)
    except SearchError as exc:
        _etapa("O tribunal não respondeu à consulta")
        return str(exc)
    _etapa(_respondeu(consulta))
    anotar_filtros(consulta.get("filtros") or {})
    return _resposta_lida(consulta, leitura)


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
            _etapa(f"Lendo a página {pagina} para deixar de fora {excluir}")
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
    encontrada = _sem_acento(achada)
    fora = _sem_acento(nome)
    return bool(encontrada) and (encontrada == fora or fora in encontrada)


def _sem_acento(texto: str) -> str:
    normal = unicodedata.normalize("NFKD", texto)
    return "".join(char for char in normal if not unicodedata.combining(char)).casefold()


def _ajuste_da_corte(leitura: dict[str, str], tribunal: str) -> tuple[dict[str, str], list[str]]:
    """No TJDFT um intervalo não entra. No TRT e no TJES a data é a de juntada."""
    avisos: list[str] = []
    if tribunal != "TJSP" and (leitura.get("classe") or leitura.get("excluir_classe")):
        classe = leitura.get("classe") or leitura.get("excluir_classe") or ""
        leitura = {chave: valor for chave, valor in leitura.items() if chave not in {"classe", "excluir_classe"}}
        if classe and not leitura.get("ementa"):
            leitura = {**leitura, "ementa": classe}
        avisos.append("Nesta corte a classe entra como termo, não como filtro.")
    if tribunal in _SO_DIA and leitura.get("inicio") and leitura.get("inicio") != leitura.get("fim"):
        leitura = {**leitura, "inicio": "", "fim": ""}
        avisos.append("Nesta corte a leitura não envia o período.")
    if tribunal in _JUNTADA:
        avisos.append("A data é a de juntada.")
    return leitura, avisos


def _resposta_lida(consulta: dict, leitura: dict[str, str]) -> str:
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


def _recorte(filtros: dict[str, str], pergunta: str, fio: str = "") -> str:
    hoje = f"Hoje é {_hoje()}."
    bloco = ""
    if fio:
        bloco = (
            "O fio inteiro desta conversa, da primeira mensagem até a anterior, está abaixo. "
            "Use esse fio, e não só a mensagem anterior. "
            "Sem filtro de data, ignora a data, sem período, tira a data ou qualquer data "
            "deixa inicio e fim vazios e mantém a ementa do fio.\n\n"
            f"{fio}\n\n"
        )
    if not filtros:
        miolo = f"{bloco}{pergunta}" if pergunta or bloco else ""
        return f"{hoje}\n\n{miolo}" if miolo else hoje
    campos = "; ".join(f"{chave}={valor}" for chave, valor in filtros.items())
    return (
        f"{hoje} A pessoa continua a mesma consulta. Repita estes filtros e mude só o recorte: {campos}. "
        "Semana passada, mês passado, ontem, hoje, um ano e um intervalo de datas vão em inicio e fim, "
        "no formato DD/MM/AAAA, as duas datas. Um ano, sem um número, vai da mesma data no ano anterior até hoje. "
        "Em 2024, use 01/01 e 31/12 desse ano. Não mantenha o período antigo e não coloque o ano em ementa nem em livre. "
        "Se ela disser qual é o termo, a ementa passa a ser só esse termo. "
        "Sem filtro de data, ignora a data, sem período, tira a data ou qualquer data deixa inicio e fim vazios. "
        "A página volta a 1. Só use outra página se a pessoa pedir a próxima. "
        "Ou e não na frase viram OU e NÃO na ementa. O e-SAJ aplica esses operadores. "
        "Qualquer classe, menos uma classe, exceto uma classe ou sem uma classe deixa o campo classe vazio. "
        "A classe citada depois de menos ou exceto não entra no campo classe. "
        "Se ela mudar o assunto, comece outra consulta.\n\n"
        f"{bloco}{pergunta}"
    )


def _linhas_do_fio(mensagens: list[dict]) -> str:
    """O que a pessoa escreveu e a consulta de cada resposta, sem reenviar a ementa do julgado."""
    linhas = []
    for mensagem in mensagens:
        bruto = str(mensagem.get("texto") or "")
        texto = " ".join(bruto.split())
        if not texto:
            continue
        if mensagem.get("papel") == "user":
            linhas.append(f"Pessoa: {texto[:800]}")
            continue
        resumo = _resumo_da_resposta(bruto)
        if resumo:
            linhas.append(f"Resposta: {resumo}")
    fio = "\n".join(linhas)
    if len(fio) <= 8000:
        return fio
    return fio[-8000:]


def _resumo_da_resposta(texto: str) -> str:
    consulta = ""
    for linha in texto.splitlines():
        limpa = " ".join(linha.split())
        if limpa.lower().startswith("consulta no "):
            consulta = limpa
            break
    bruto = consulta or " ".join(texto.split())
    for marca in ("Processo:", "Ementa:"):
        indice = bruto.find(marca)
        if indice > 0:
            bruto = bruto[:indice]
    bruto = bruto.strip()
    if not bruto or bruto.lower().startswith(("processo:", "ementa:")):
        return ""
    return bruto[:240]


def anotar_filtros(bruto: dict) -> None:
    """Guarda os filtros da ferramenta desta chamada, para o recorte seguinte."""
    _consulta.set(_limpar_filtros(bruto))


def _limpar_filtros(bruto: dict) -> dict[str, str]:
    if not isinstance(bruto, dict):
        return {}
    limpo: dict[str, str] = {}
    for chave in _FILTROS:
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


_OUTRA_PAGINA = re.compile(
    r"\b(?:proxim[ao] pagin\w*|pagina\s*[123]|outra pagina|mais uma pagina)\b"
)


def _primeira_pagina(pergunta: str, consulta: dict) -> dict:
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
    _etapa("Voltando à primeira página com decisões")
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
    return bool(_OUTRA_PAGINA.search(_sem_acento(trecho)))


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


def _perguntar(pergunta: str, sessao: str, documento: str = "", client=None) -> str:
    import tjsp_cjsg.chat as entrada

    return entrada.perguntar(pergunta, sessao, documento)


def perguntar(pergunta: str, sessao: str, documento: str = "", client=None) -> str:
    _consulta.set({})
    _estruturado.set(None)
    harness_arn = os.environ["HARNESS_ARN"]
    agent = client or _client()
    _etapa("O agente está montando a busca")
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
                    _etapa("O tribunal respondeu; montando a resposta")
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
    anotar_filtros(_ultimos_filtros(tool_blocks, tool_json))
    consulta = _primeira_pagina(pergunta, _ultima_consulta(tool_blocks, tool_json))
    anotar_filtros(consulta.get("filtros") or {})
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


def _ultimos_filtros(tool_blocks: dict[int, list[str]], tool_json: list[object]) -> dict:
    found: dict = {}
    for index in sorted(tool_blocks):
        batch = _achar_filtros("".join(tool_blocks[index]))
        if batch:
            found = batch
    for payload in tool_json:
        batch = _achar_filtros(payload)
        if batch:
            found = batch
    return found


def _achar_filtros(value: object) -> dict:
    found: dict = {}

    def visitar(item: object) -> None:
        nonlocal found
        if isinstance(item, dict):
            filtros = item.get("filtros")
            if isinstance(filtros, dict) and filtros:
                found = filtros
            for child in item.values():
                visitar(child)
            return
        if isinstance(item, list):
            for child in item:
                visitar(child)
            return
        if isinstance(item, str):
            text = item.strip()
            if text.startswith("{") or text.startswith("["):
                try:
                    parsed = json.loads(text)
                except json.JSONDecodeError:
                    return
                visitar(parsed)

    visitar(value)
    return found


def _ultima_consulta(tool_blocks: dict[int, list[str]], tool_json: list[object]) -> dict:
    bruto: dict = {}
    for index in sorted(tool_blocks):
        achado = _achar_consulta("".join(tool_blocks[index]))
        if achado:
            bruto = achado
    for payload in tool_json:
        achado = _achar_consulta(payload)
        if achado:
            bruto = achado
    decisoes = _ultimas_decisoes(tool_blocks, tool_json)
    lista = bruto.get("decisoes")
    total = bruto.get("total")
    return {
        "decisoes": decisoes,
        "total": total if isinstance(total, int) else None,
        "mostradas": len(lista) if isinstance(lista, list) else len(decisoes),
        "filtros": bruto.get("filtros") if isinstance(bruto.get("filtros"), dict) else {},
        "busca_ampla": bool(bruto.get("busca_ampla")),
    }


def _achar_consulta(value: object) -> dict:
    found: dict = {}

    def visitar(item: object) -> None:
        nonlocal found
        if isinstance(item, dict):
            if isinstance(item.get("decisoes"), list) and "total" in item:
                found = item
            for child in item.values():
                visitar(child)
            return
        if isinstance(item, list):
            for child in item:
                visitar(child)
            return
        if isinstance(item, str):
            text = item.strip()
            parsed = _ler_json(text)
            if parsed is None:
                recuperado = _recuperar_consulta(text)
                if recuperado:
                    found = recuperado
                return
            visitar(parsed)

    visitar(value)
    return found


def _ultimas_decisoes(tool_blocks: dict[int, list[str]], tool_json: list[object]) -> list[dict]:
    found: list[dict] = []
    for index in sorted(tool_blocks):
        batch: list[dict] = []
        _coletar("".join(tool_blocks[index]), batch)
        if batch:
            found = batch
    for payload in tool_json:
        batch = []
        _coletar(payload, batch)
        if batch:
            found = batch
    return found


def _coletar(value: object, found: list[dict]) -> None:
    if isinstance(value, dict):
        decisoes = value.get("decisoes")
        if isinstance(decisoes, list):
            found.extend(item for item in decisoes if isinstance(item, dict) and item.get("ementa"))
        for child in value.values():
            _coletar(child, found)
        return
    if isinstance(value, list):
        for child in value:
            _coletar(child, found)
        return
    if isinstance(value, str):
        text = value.strip()
        parsed = _ler_json(text)
        if parsed is None:
            found.extend(item for item in _objetos_de_decisao(text) if item.get("ementa"))
            return
        _coletar(parsed, found)


def _ler_json(text: str) -> object | None:
    if not text.startswith("{") and not text.startswith("["):
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def _recuperar_consulta(text: str) -> dict:
    """Lê total, filtros e decisões de um JSON cortado no meio."""
    decisoes = [item for item in _objetos_de_decisao(text) if item.get("ementa")]
    total = re.search(r'"total"\s*:\s*(\d+)', text)
    if not decisoes and not total:
        return {}
    filtros: dict = {}
    marca = text.find('"filtros"')
    if marca >= 0:
        abre = text.find("{", marca)
        if abre >= 0:
            try:
                lido, _fim = json.JSONDecoder().raw_decode(text, abre)
            except json.JSONDecodeError:
                lido = {}
            if isinstance(lido, dict):
                filtros = lido
    consulta = {
        "decisoes": decisoes,
        "busca_ampla": bool(re.search(r'"busca_ampla"\s*:\s*true', text)),
        "filtros": filtros,
    }
    if total:
        consulta["total"] = int(total.group(1))
    return consulta


def _objetos_de_decisao(text: str) -> list[dict]:
    marca = text.find('"decisoes"')
    if marca < 0:
        return []
    abre = text.find("[", marca)
    if abre < 0:
        return []
    decoder = json.JSONDecoder()
    indice = abre + 1
    limite = len(text)
    achados: list[dict] = []
    while indice < limite:
        while indice < limite and text[indice] in " \n\r\t,":
            indice += 1
        if indice >= limite or text[indice] != "{":
            break
        try:
            objeto, fim = decoder.raw_decode(text, indice)
        except json.JSONDecodeError:
            break
        if isinstance(objeto, dict):
            achados.append(objeto)
        indice = fim
    return achados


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


def _http(status: int, body, cookies: list[str] | None = None) -> dict:
    payload = "" if body == "" else json.dumps(body, ensure_ascii=False)
    headers = cabecalhos()
    headers.update(_anotacoes.get())
    headers["content-type"] = "application/json; charset=utf-8"
    response = {
        "statusCode": status,
        "headers": headers,
        "body": payload,
    }
    if cookies:
        response["cookies"] = cookies
    return response


def _corpo(event: dict) -> bytes:
    raw = event.get("body") or ""
    if event.get("isBase64Encoded") and raw:
        return base64.b64decode(raw)
    if isinstance(raw, bytes):
        return raw
    return str(raw).encode("utf-8")


def _header(event: dict, name: str) -> str:
    headers = event.get("headers") or {}
    for key, value in headers.items():
        if str(key).lower() == name:
            return str(value)
    return ""


def _oauth(path: str) -> bool:
    from tjsp_cjsg.infra.mcp.oauth import caminho

    return caminho(path)


def _path(event: dict) -> str:
    raw = event.get("requestContext", {}).get("http", {}).get("path", "/")
    path = "/" + str(raw).strip("/")
    return "/" if path == "/" else path.rstrip("/")


def _json(event: dict) -> dict:
    raw = event.get("body") or ""
    if event.get("isBase64Encoded") and raw:
        raw = base64.b64decode(raw).decode("utf-8")
    if not raw:
        return {}
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError("O pedido não é um JSON válido.") from exc
    if not isinstance(payload, dict):
        raise ValueError("O pedido precisa ser um objeto.")
    limpo = sanitizar(payload)
    if not isinstance(limpo, dict):
        raise ValueError("O pedido precisa ser um objeto.")
    return limpo


def _share_path(path: str) -> str:
    parts = [piece for piece in path.split("/") if piece]
    if len(parts) == 2 and parts[0] == "compartilhamentos":
        return parts[1]
    return ""


def _conversation_path(path: str) -> tuple[str, str]:
    parts = [piece for piece in path.split("/") if piece]
    if len(parts) >= 2 and parts[0] == "conversations":
        action = parts[2] if len(parts) > 2 else ""
        return parts[1], action
    return "", ""
