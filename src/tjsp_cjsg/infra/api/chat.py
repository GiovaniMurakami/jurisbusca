"""Entrada HTTP da página. Encaminha cada rota ao caso de uso e guarda a conta."""

from __future__ import annotations

import os
import uuid

from tjsp_cjsg.casos_de_uso.conta.cookie import clear_cookie, cookie_header, read_cookie
from tjsp_cjsg.casos_de_uso.consulta.busca_real import eh_busca_real
from tjsp_cjsg.casos_de_uso.consulta.contexto import _desfecho, _estruturado, montar_desfecho
from tjsp_cjsg.composicao import casos
from tjsp_cjsg.dominio.erros import AuthError
from tjsp_cjsg.helpers.seguranca import (
    MAX_CORPO,
    LimiteExcedido,
    identidades,
    origem_permitida,
    regra,
    reservar,
)
from tjsp_cjsg.infra.api.agente import com_tribunal, erro_publico, perguntar_ao_agente
from tjsp_cjsg.infra.api.anonima import atender_busca_anonima
from tjsp_cjsg.infra.api.envio import enviar
from tjsp_cjsg.infra.api.escritorio import inteiro, rotas_do_escritorio
from tjsp_cjsg.infra.api.http import (
    anotacoes,
    cabecalho,
    caminho_do_evento,
    conversa_e_acao,
    corpo_bruto,
    json_do_pedido,
    parse_body,
    responder,
    token_compartilhado,
    tribunal_informado,
)


def handler(event, context):
    pedido = event.get("requestContext", {}).get("requestId") or uuid.uuid4()
    token = anotacoes.set({"x-request-id": str(pedido)})
    try:
        return _tratar(event)
    finally:
        anotacoes.reset(token)


def _tratar(event: dict) -> dict:
    method = event.get("requestContext", {}).get("http", {}).get("method", "POST")
    path = caminho_do_evento(event)
    if not origem_permitida(cabecalho(event, "origin")) and path != "/mcp" and not _oauth(path):
        return responder(403, {"erro": "Origem não permitida."})
    if len(corpo_bruto(event)) > MAX_CORPO:
        return responder(413, {"erro": "O pedido passou do tamanho permitido."})
    if method == "OPTIONS":
        if path == "/mcp":
            resposta = responder(204, "")
            resposta["headers"].update(_cors_mcp())
            return resposta
        return responder(204, "")
    if path == "/stripe/webhook" and method == "POST":
        return _webhook(event)
    try:
        if _oauth(path):
            _anotar(_reservar(event, {}, method, path))
            from tjsp_cjsg.infra.mcp.oauth import atender as atender_oauth

            return atender_oauth(event, method, path)
        body = json_do_pedido(event)
        _anotar(_reservar(event, body, method, path))
        if path in {"", "/"} and method == "POST":
            return _legacy(event)
        if path == "/mcp":
            return _mcp(event, method)
        return _route(event, method, path, body)
    except LimiteExcedido as exc:
        _anotar(exc.cabecalhos)
        return responder(429, {"erro": str(exc)})
    except AuthError as exc:
        return responder(exc.status, {"erro": str(exc)})
    except ValueError as exc:
        return responder(400, {"erro": str(exc)})
    except Exception as exc:
        return responder(502, {"erro": erro_publico(exc)})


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
    atual = dict(anotacoes.get())
    atual.update(extras)
    anotacoes.set(atual)


def _legacy(event) -> dict:
    email = casos.identificar_sessao().executar(read_cookie(event))
    if email is None:
        return responder(401, {"erro": "Entre para continuar."})
    tribunal = ""
    try:
        casos.exigir_senha_nova().executar(email)
        casos.exigir_termos().executar(email)
        casos.exigir_mensagem().executar(email)
        casos.exigir_recurso().executar(email, "mcp")
        pergunta, documento, sessao, tribunal = parse_body(event)
        _estruturado.set(None)
        _desfecho.set(None)
        resposta = perguntar_ao_agente(com_tribunal(pergunta, tribunal), sessao, documento)
        busca = _desfecho.get() or montar_desfecho(tribunal or "TJSP", "conversa")
        if eh_busca_real(busca):
            casos.registrar_mensagem().executar(email, "ia", busca=busca)
    except AuthError as exc:
        return responder(exc.status, {"erro": str(exc)})
    except ValueError as exc:
        return responder(400, {"erro": str(exc)})
    except Exception as exc:
        casos.registrar_mensagem().falhou(email, tribunal or "TJSP", "agente")
        return responder(502, {"erro": erro_publico(exc)})
    corpo = {
        "resposta": resposta,
        "sessao": sessao,
        "consumiuBusca": eh_busca_real(_desfecho.get() or montar_desfecho(tribunal or "TJSP", "conversa")),
    }
    if _estruturado.get():
        corpo["estruturado"] = _estruturado.get()
    return responder(200, corpo)


def _mcp(event: dict, method: str) -> dict:
    from tjsp_cjsg.infra.mcp.remoto import atender

    status, body, extra = atender(event, method, email_de=_email_do_acesso, chamar=_chamar_mcp)
    resposta = responder(status, body)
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
    """Sem o aceite vigente, a IA recebe 401 e refaz a autorização, que é onde a pessoa aceita os termos."""
    if not token:
        return None
    email = casos.identificar_sessao().executar(token) or casos.identificar_conexao().executar(token)
    if email and not casos.ler_termos().executar(email)["aceito"]:
        raise AuthError("Aceite os termos e a política de privacidade na autorização da conexão.", 401)
    return email


def _chamar_mcp(email: str, pergunta: str, documento: str, tribunal: str, sessao: str) -> tuple[str, bool, dict | None]:
    corte = ""
    try:
        corte = tribunal_informado(tribunal) if str(tribunal).strip() else ""
        casos.exigir_senha_nova().executar(email)
        casos.exigir_termos().executar(email)
        casos.exigir_mensagem().executar(email)
        casos.exigir_recurso().executar(email, "mcp")
        _estruturado.set(None)
        _desfecho.set(None)
        resposta = perguntar_ao_agente(com_tribunal(pergunta, corte), sessao, documento)
        busca = _desfecho.get() or montar_desfecho(corte or "TJSP", "conversa")
        if eh_busca_real(busca):
            casos.registrar_mensagem().executar(email, "ia", busca=busca)
    except AuthError as exc:
        return str(exc), True, None
    except ValueError as exc:
        return str(exc), True, None
    except Exception as exc:
        casos.registrar_mensagem().falhou(email, corte or "TJSP", "agente")
        return erro_publico(exc), True, None
    return resposta, False, _estruturado.get()


def _route(event: dict, method: str, path: str, body: dict) -> dict:
    secure = os.environ.get("COOKIE_SECURE", "true") != "false"
    if path == "/signup" and method == "POST":
        if os.environ.get("CADASTRO_ABERTO", "true") == "false":
            return responder(403, {"erro": "O cadastro está fechado no momento."})
        email = str(body.get("email") or "").strip().lower()
        casos.cadastrar_conta().executar(
            email, str(body.get("password") or ""), body.get("aceite") is True, body.get("origem"), body.get("cortesia")
        )
        return responder(201, {"email": email, "confirmacao": "enviada"})
    if path == "/confirmar" and method == "POST":
        email, token = casos.confirmar_email().executar(str(body.get("token") or ""))
        return responder(200, {"email": email, "termos": casos.ler_termos().executar(email)}, [cookie_header(token, secure=secure)])
    if path == "/email/reenviar" and method == "POST":
        casos.reenviar_confirmacao().executar(str(body.get("email") or ""))
        return responder(200, {"enviado": True})
    if path == "/senha/esqueci" and method == "POST":
        casos.pedir_redefinicao().executar(str(body.get("email") or ""))
        return responder(200, {"enviado": True})
    if path == "/senha/redefinir" and method == "POST":
        email, token = casos.redefinir_senha().executar(str(body.get("token") or ""), str(body.get("password") or ""))
        return responder(200, {"email": email, "termos": casos.ler_termos().executar(email)}, [cookie_header(token, secure=secure)])
    if path == "/login" and method == "POST":
        email = str(body.get("email") or "").strip().lower()
        token = casos.entrar().executar(email, str(body.get("password") or ""))
        conta = {"email": email, "termos": casos.ler_termos().executar(email), "trocarSenha": casos.exigir_senha_nova().pendente(email)}
        return responder(200, conta, [cookie_header(token, secure=secure)])
    if path == "/logout" and method == "POST":
        casos.sair().executar(read_cookie(event))
        return responder(204, "", [clear_cookie(secure=secure)])
    if path == "/planos" and method == "GET":
        return responder(200, {"planos": casos.listar_planos().executar()})
    if path == "/cortesia" and method == "GET":
        link = casos.ler_cortesia().executar((event.get("queryStringParameters") or {}).get("token"))
        if link is None:
            return responder(404, {"erro": "Este link de cortesia não vale mais."})
        return responder(200, {"mensagens": link["mensagens"], "validade": link["validade"]})
    if path == "/termos" and method == "GET":
        return responder(200, casos.ler_termos().publico())
    if path == "/eventos" and method == "POST":
        casos.registrar_evento().executar(str(body.get("evento") or ""), str(body.get("canal") or "direto"))
        return responder(204, "")
    if path == "/busca-anonima" and method == "POST":
        return atender_busca_anonima(event, body)
    share_token = token_compartilhado(path)
    if share_token and method == "GET":
        return responder(200, casos.ler_compartilhamento().executar(share_token))
    email = casos.identificar_sessao().executar(read_cookie(event))
    if email is None:
        raise AuthError("Entre para continuar.", 401)
    if path == "/conta/senha" and method == "POST":
        token = casos.trocar_senha().executar(email, str(body.get("atual") or ""), str(body.get("nova") or ""))
        return responder(200, {"email": email, "termos": casos.ler_termos().executar(email)}, [cookie_header(token, secure=secure)])
    trocar = casos.exigir_senha_nova().pendente(email)
    if path == "/me" and method == "GET":
        return responder(
            200,
            {
                "email": email,
                "assinatura": None if trocar else casos.resumir_assinatura().executar(email),
                "termos": casos.ler_termos().executar(email),
                "trocarSenha": trocar,
            },
        )
    if trocar:
        raise AuthError("Troque a senha provisória para continuar.", 403)
    if path == "/feedback" and method == "POST":
        corte = tribunal_informado(body.get("tribunal")) if str(body.get("tribunal") or "").strip() else ""
        criado = casos.registrar_feedback().executar(
            email,
            str(body.get("mensagem") or ""),
            tipo=str(body.get("tipo") or "sugestao"),
            tribunal=corte,
        )
        return responder(201, criado)
    if path == "/conta/consumo" and method == "GET":
        return responder(200, {"consumo": casos.ler_consumo().executar(email)})
    if path == "/conta/termos" and method == "POST":
        if body.get("aceite") is not True:
            raise AuthError("Aceite os termos e a política de privacidade para continuar.")
        casos.aceitar_termos().executar(email)
        return responder(204, "")
    if path == "/conta" and method == "DELETE":
        casos.apagar_conta().executar(email, str(body.get("password") or ""), read_cookie(event))
        return responder(204, "", [clear_cookie(secure=secure)])
    if path == "/assinatura/checkout" and method == "POST":
        casos.exigir_termos().executar(email)
        usuarios = inteiro(body.get("usuarios"), 1)
        url = casos.abrir_checkout().executar(email, str(body.get("plano") or ""), str(body.get("retorno") or ""), usuarios)
        casos.registrar_evento().executar("checkout", do_site=False)
        return responder(200, {"url": url})
    if path == "/escritorio" or path.startswith("/escritorio/"):
        return rotas_do_escritorio(email, method, path, body)
    if path == "/assinatura/sincronizar" and method == "POST":
        return responder(200, {"assinatura": casos.sincronizar_assinatura().executar(email)})
    if path == "/assinatura/renovacao" and method == "POST":
        if not isinstance(body.get("manter"), bool):
            raise ValueError("Diga se a renovação continua.")
        return responder(200, {"assinatura": casos.alterar_renovacao().executar(email, body["manter"])})
    if path == "/conversations" and method == "GET":
        return responder(200, {"conversas": casos.listar_conversas().executar(email)})
    if path == "/conversations/arquivadas" and method == "GET":
        return responder(200, {"conversas": casos.listar_conversas().executar(email, arquivadas=True)})
    if path == "/conversations" and method == "POST":
        casos.exigir_termos().executar(email)
        casos.exigir_mensagem().executar(email)
        return responder(201, casos.criar_conversa().executar(email))
    conversation_id, action = conversa_e_acao(path)
    if conversation_id and action == "arquivo" and method == "POST":
        if not isinstance(body.get("arquivada"), bool):
            raise ValueError("Diga se a conversa fica arquivada.")
        return responder(200, casos.arquivar_conversa().executar(email, conversation_id, body["arquivada"]))
    if conversation_id and action == "compartilhar" and method == "POST":
        return responder(200, {"token": casos.compartilhar_conversa().executar(email, conversation_id)})
    if conversation_id and action == "" and method == "GET":
        return responder(200, casos.buscar_conversa().executar(email, conversation_id))
    if conversation_id and action == "andamento" and method == "GET":
        envio = str((event.get("queryStringParameters") or {}).get("envio") or "")
        return responder(200, casos.ler_andamento().executar(email, conversation_id, envio))
    if conversation_id and action == "" and method == "DELETE":
        casos.apagar_conversa().executar(email, conversation_id)
        return responder(204, "")
    if conversation_id and action == "messages" and method == "POST":
        return enviar(email, conversation_id, body)
    raise AuthError("Caminho não encontrado.", 404)


def _webhook(event: dict) -> dict:
    try:
        casos.receber_evento_stripe().executar(corpo_bruto(event), cabecalho(event, "stripe-signature"))
    except ValueError as exc:
        return responder(400, {"erro": str(exc)})
    except AuthError as exc:
        return responder(exc.status, {"erro": str(exc)})
    except Exception as exc:
        return responder(502, {"erro": erro_publico(exc)})
    return responder(200, {"recebido": True})


def _oauth(path: str) -> bool:
    from tjsp_cjsg.infra.mcp.oauth import caminho

    return caminho(path)
