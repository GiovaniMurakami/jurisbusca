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
from tjsp_cjsg.dominio.erros import AuthError, SearchError
from tjsp_cjsg.infra.busca.classes import resolve_classe
from tjsp_cjsg.infra.busca.pesquisa import SearchParams, search

_MAX_PERGUNTA = 2000
_MAX_DOCUMENTO = 12000
_MIN_SESSAO = 33
_anotacoes: ContextVar[dict[str, str]] = ContextVar("anotacoes", default={})
_consulta: ContextVar[dict[str, str]] = ContextVar("consulta", default={})
_continuidade: ContextVar[bool] = ContextVar("continuidade", default=False)
_anterior_ementa: ContextVar[str] = ContextVar("anterior_ementa", default="")
_avisos: ContextVar[tuple[str, ...]] = ContextVar("avisos", default=())
_corte: ContextVar[str] = ContextVar("corte", default="")
_SEM_PERIODO = {"TJDFT", "TJES", "TJPA"}
_JUNTADA = {"TJES", "TRT15"}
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
    if not origem_permitida(_header(event, "origin")):
        return _http(403, {"erro": "Origem não permitida."})
    if len(_corpo(event)) > MAX_CORPO:
        return _http(413, {"erro": "O pedido passou do tamanho permitido."})
    if method == "OPTIONS":
        return _http(204, "")
    if path == "/stripe/webhook" and method == "POST":
        return _webhook(event)
    try:
        body = _json(event)
        _anotar(_reservar(event, body, method, path))
        if path in {"", "/"} and method == "POST":
            return _legacy(event)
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
        resposta = _perguntar(com_tribunal(pergunta, tribunal), sessao, documento)
        casos.registrar_mensagem().executar(email)
    except AuthError as exc:
        return _http(exc.status, {"erro": str(exc)})
    except ValueError as exc:
        return _http(400, {"erro": str(exc)})
    except Exception as exc:
        return _http(502, {"erro": erro_publico(exc)})
    return _http(200, {"resposta": resposta, "sessao": sessao})


def _route(event: dict, method: str, path: str, body: dict) -> dict:
    secure = os.environ.get("COOKIE_SECURE", "true") != "false"
    if path == "/signup" and method == "POST":
        email = str(body.get("email") or "").strip().lower()
        token = casos.cadastrar_conta().executar(email, str(body.get("password") or ""), body.get("aceite") is True)
        return _http(201, {"email": email, "termos": casos.ler_termos().executar(email)}, [cookie_header(token, secure=secure)])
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
    sessao = casos.sessao_do_agente().executar(email, conversation_id)
    filtros, seguinte, fio = _filtros_do_fio(email, conversation_id)
    token_continuidade = _continuidade.set(seguinte)
    token_anterior = _anterior_ementa.set(filtros.get("ementa", ""))
    token_avisos = _avisos.set(())
    token_corte = _corte.set(tribunal or "TJSP")
    leitura = None if documento else _leitura(pergunta, filtros)
    pedido = _recorte(filtros, pergunta, fio)
    etapa = casos.buscar_conversa().etapa(email, conversation_id)
    modo = "modelo" if documento else intencao(pergunta, filtros, etapa, _hoje_data())
    if (
        modo == "pesquisa"
        and etapa == "filtro"
        and not filtros.get("ementa")
        and not so_confirma(pergunta)
        and _so_classe(pergunta)
    ):
        modo = "filtro"
    _consulta.set({})
    try:
        return _enviar_mensagem(
            email,
            conversation_id,
            pergunta,
            documento,
            tribunal,
            sessao,
            leitura,
            pedido,
            filtros,
            modo,
            etapa,
        )
    finally:
        _continuidade.reset(token_continuidade)
        _anterior_ementa.reset(token_anterior)
        _avisos.reset(token_avisos)
        _corte.reset(token_corte)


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
        leitura_card = leitura or _completar_leitura(pergunta, filtros)
        filtros_card = _filtros_gravados(leitura_card, filtros)
        return _gravar_troca(
            email,
            conversation_id,
            pergunta,
            _cartao(filtros_card, tribunal),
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


def _completar_leitura(pergunta: str, filtros: dict[str, str]) -> dict[str, str] | None:
    dito = tema_dito(pergunta, _hoje_data())
    if not dito:
        return None
    classe = _nome_de_classe(dito)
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


def _cartao(filtros: dict[str, str], tribunal: str) -> str:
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
    if corte in _SEM_PERIODO:
        linhas.append("Nesta corte a leitura não envia o período.")
    elif corte in _JUNTADA and filtros.get("inicio"):
        linhas.append("A data é a de juntada.")
    abertos = []
    if not filtros.get("ementa"):
        abertos.append("o tema, em poucas palavras")
    if corte not in _SEM_PERIODO and not (filtros.get("inicio") and filtros.get("fim")):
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


def _filtros_do_fio(email: str, conversation_id: str) -> tuple[dict[str, str], bool, str]:
    conversa = casos.buscar_conversa()
    filtros = conversa.filtros(email, conversation_id)
    hoje = _hoje_data()
    frases = []
    seguinte = False
    mensagens = conversa.executar(email, conversation_id)["mensagens"]
    for mensagem in mensagens:
        if mensagem.get("papel") != "user":
            seguinte = True
            continue
        texto = str(mensagem.get("texto") or "")
        dito = tema_dito(texto, hoje)
        if dito and _nome_de_classe(dito):
            continue
        frases.append(texto)
    ementa = ementa_do_fio(frases, filtros.get("ementa", ""), hoje)
    if ementa:
        filtros = {**filtros, "ementa": ementa}
    return filtros, seguinte, _linhas_do_fio(mensagens)


def _nome_de_classe(texto: str) -> str:
    try:
        _codigo, nome = resolve_classe(texto)
    except SearchError:
        return ""
    return nome


def _leitura(pergunta: str, filtros: dict[str, str]) -> dict[str, str] | None:
    leitura = entender(pergunta, filtros, _hoje_data())
    if leitura is None:
        return None
    if leitura.get("excluir_classe"):
        nome = _nome_de_classe(leitura["excluir_classe"])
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
    leitura = _classe_no_lugar_do_tema(leitura, filtros)
    if leitura and leitura.get("classe"):
        leitura.pop("excluir_classe", None)
    return leitura


def _classe_no_lugar_do_tema(leitura: dict[str, str], filtros: dict[str, str]) -> dict[str, str] | None:
    tema = leitura.get("tema") or ""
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
    pedido = SearchParams(
        ementa=leitura.get("ementa", ""),
        livre=leitura.get("livre", ""),
        processo=leitura.get("processo", ""),
        classe=classe,
        inicio=leitura.get("inicio", ""),
        fim=leitura.get("fim", ""),
        tribunal=tribunal,
    )
    try:
        consulta = _buscar_sem_classe(pedido, excluir) if excluir else search(pedido)
    except SearchError as exc:
        return str(exc)
    anotar_filtros(consulta.get("filtros") or {})
    return _resposta_lida(consulta, leitura)


def _buscar_sem_classe(pedido: SearchParams, excluir: str) -> dict:
    """O e-SAJ inclui uma classe. A amostra é que deixa a classe citada de fora."""
    consulta: dict = {}
    escolhidas: list[dict] = []
    for pagina in (1, 2, 3):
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
            if len(escolhidas) == 5:
                break
        if len(escolhidas) == 5:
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
    """TJDFT, TJES e TJPA não recebem período. No TRT-15 e no TJES a data é a de juntada."""
    avisos: list[str] = []
    if tribunal in _SEM_PERIODO and (leitura.get("inicio") or leitura.get("fim")):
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
    harness_arn = os.environ["HARNESS_ARN"]
    agent = client or _client()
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


_CNJ = re.compile(r"\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}")
_PROCESSO_CAMPO = re.compile(
    r"^\s*(?:\d{1,2}\.\s*)?(?:\*\*)?(?:n[úu]mero do processo|processo)(?:\*\*)?\s*:",
    re.I,
)


def incluir_ementas(
    texto: str,
    decisoes: list[dict],
    *,
    total: int | None = None,
    mostradas: int | None = None,
    filtros: dict | None = None,
    ampla: bool = False,
) -> str:
    """Coloca a ementa inteira de cada processo citado, uma vez só, junto dele."""
    if len(decisoes) > 5:
        decisoes = decisoes[:5]
    linhas = texto.split("\n")
    oficiais = [
        " ".join(str(item.get("ementa") or "").split())
        for item in decisoes
        if str(item.get("ementa") or "").strip()
    ]
    for item in decisoes:
        ementa = " ".join(str(item.get("ementa") or "").split())
        processo = str(item.get("processo") or "").strip()
        if not ementa:
            continue
        linhas = _sem_copia(linhas, ementa)
        linhas = _colocar_ementa(linhas, ementa, processo, oficiais)
    oficiais_texto = set(oficiais)
    if oficiais_texto:
        linhas = [
            linha
            for linha in linhas
            if not linha.strip().startswith("Ementa:") or _corpo_ementa(linha) in oficiais_texto
        ]
    linhas = _garantir_ementas(linhas, decisoes)
    fechado = _com_fechamento("\n".join(linhas).strip(), decisoes, filtros or {})
    quantidade = mostradas if mostradas is not None else len(decisoes)
    if quantidade > 5:
        quantidade = 5
    return _com_total(
        fechado,
        total,
        quantidade,
        ampla=ampla,
        decisoes=decisoes,
        filtros=filtros or {},
    )


_CONVITE = (
    "Caso queira explorar mais julgados ou refinar a busca, "
    "dá para ajustar o recorte e manter o tema."
)
_DESPEDIDA = "Se precisar de outro recorte, é só dizer."
_PASSOS_GENERICOS = (
    "- Período: datas de início e fim do julgamento.",
    "- Classe: o tipo de processo, como uma apelação.",
    "- Expressão mais específica: um termo mais estreito da ementa.",
)
_FECHAMENTO = "\n".join(
    [
        "Próximos passos",
        "",
        _CONVITE,
        "",
        *_PASSOS_GENERICOS,
        "",
        _DESPEDIDA,
    ]
)
_FECHAMENTO_CURTO = "\n".join(["Próximos passos", "", *_PASSOS_GENERICOS])
def _com_fechamento(texto: str, decisoes: list[dict] | None = None, filtros: dict | None = None) -> str:
    """Se o modelo já fechou a conversa, o bloco fica. A função só escreve quando ele falta."""
    if not any(_PROCESSO_CAMPO.match(linha.replace("**", "")) for linha in texto.split("\n")):
        return texto
    if re.search(r"próximos passos", texto, re.I):
        return texto
    return f"{texto.rstrip()}\n\n{_montar_fechamento(decisoes or [], filtros or {})}"


def _montar_fechamento(decisoes: list[dict], filtros: dict) -> str:
    periodo = _sugerir_periodo(decisoes, filtros)
    classe = _sugerir_classe(decisoes, filtros)
    expressao = _sugerir_expressao(decisoes, filtros)
    curto = _continuidade.get()
    if not any((periodo, classe, expressao)):
        return _FECHAMENTO_CURTO if curto else _FECHAMENTO
    linhas = ["Próximos passos", ""]
    if not curto:
        linhas.extend([_CONVITE, ""])
    linhas.extend(
        [
            _passo("Período", f"o {periodo}" if periodo else "", "datas de início e fim do julgamento."),
            _passo("Classe", classe, "o tipo de processo, como uma apelação."),
            _passo(
                "Expressão mais específica",
                f'"{expressao}"' if expressao else "",
                "um termo mais estreito da ementa.",
            ),
        ]
    )
    if not curto:
        linhas.extend(["", _DESPEDIDA])
    return "\n".join(linhas)


def _passo(rotulo: str, valor: str, vazio: str) -> str:
    if not valor:
        return f"- {rotulo}: {vazio}"
    return f"- {rotulo}: {valor if valor.endswith('.') else valor + '.'}"


def _sugerir_periodo(decisoes: list[dict], filtros: dict) -> str:
    if filtros.get("inicio"):
        return ""
    anos = [
        int(str(item.get("data_julgamento"))[-4:])
        for item in decisoes
        if re.fullmatch(r"\d{2}/\d{2}/\d{4}", str(item.get("data_julgamento") or ""))
    ]
    if not anos:
        return ""
    return f"ano de {max(anos)}"


def _sugerir_classe(decisoes: list[dict], filtros: dict) -> str:
    atual = str(filtros.get("classe_nome") or "").strip().casefold()
    return _outro(_mais_comum(decisoes, "classe"), atual)


_RUÍDO = {
    "apelacao",
    "criminal",
    "civel",
    "recurso",
    "recursos",
    "acordao",
    "ementa",
    "julgado",
    "julgados",
    "direito",
    "processo",
    "tjsp",
    "provid",
    "provido",
    "desprovido",
    "negado",
    "provimento",
    "camara",
    "julgador",
    "relator",
    "comarca",
    "foro",
    "vara",
    "julgamento",
    "registro",
    "orgao",
}


def _sugerir_expressao(decisoes: list[dict], filtros: dict) -> str:
    termos = _termos_repetidos(decisoes, filtros)
    if len(termos) >= 2:
        return f"{termos[0]} {termos[1]}"
    return termos[0] if termos else ""


def _termos_repetidos(decisoes: list[dict], filtros: dict) -> list[str]:
    usados = {_chave(palavra) for palavra in _palavras(f"{filtros.get('ementa') or ''} {filtros.get('livre') or ''}")}
    contagem: dict[str, int] = {}
    forma: dict[str, str] = {}
    for item in decisoes:
        vistas: set[str] = set()
        for palavra in _palavras(_sem_citacao(str(item.get("ementa") or ""))):
            chave = _chave(palavra)
            if chave in usados or chave in _RUÍDO or len(chave) < 5 or chave in vistas:
                continue
            vistas.add(chave)
            contagem[chave] = contagem.get(chave, 0) + 1
            forma.setdefault(chave, palavra.lower())
    return [
        forma[chave]
        for chave, vezes in sorted(contagem.items(), key=lambda par: (-par[1], par[0]))
        if vezes >= 2
    ][:3]


def _mais_comum(decisoes: list[dict], campo: str) -> str:
    contagem: dict[str, int] = {}
    for item in decisoes:
        valor = str(item.get(campo) or "").strip()
        if valor:
            contagem[valor] = contagem.get(valor, 0) + 1
    if not contagem:
        return ""
    return sorted(contagem, key=lambda valor: (-contagem[valor], valor))[0]


def _outro(valor: str, atual: str) -> str:
    if not valor or valor.casefold() == atual:
        return ""
    return valor


def _sem_citacao(ementa: str) -> str:
    return re.split(r"\s*\((?:TJ|TRT)", ementa, maxsplit=1)[0]


def _palavras(texto: str) -> list[str]:
    return re.findall(r"[0-9A-Za-zÀ-ÿ]{4,}", texto)


def _chave(palavra: str) -> str:
    normal = unicodedata.normalize("NFKD", palavra)
    sem_acento = "".join(char for char in normal if not unicodedata.combining(char))
    return sem_acento.lower()


def _texto_da_consulta(consulta: dict) -> str:
    """A resposta com decisões sai da ferramenta, não do texto do modelo."""
    decisoes = list(consulta["decisoes"])[:5]
    total = consulta["total"]
    linhas: list[str] = []
    if isinstance(total, int):
        linhas.append(
            f"A consulta encontrou {_milhar(total)} {'julgado' if total == 1 else 'julgados'}."
        )
        if total > len(decisoes):
            if len(decisoes) == 1:
                linhas.append("A decisão abaixo é uma amostra.")
            else:
                linhas.append(f"As {len(decisoes)} decisões abaixo são uma amostra.")
        linhas.append("")
    for item in decisoes:
        processo = str(item.get("processo") or "").strip()
        if not processo:
            continue
        linhas.append(f"Processo: {processo}")
        if item.get("classe"):
            linhas.append(f"Classe: {item['classe']}")
        if item.get("relator"):
            linhas.append(f"Relator: {item['relator']}")
        if item.get("orgao_julgador"):
            linhas.append(f"Órgão Julgador: {item['orgao_julgador']}")
        if item.get("data_julgamento"):
            linhas.append(f"Data do Julgamento: {item['data_julgamento']}")
        if item.get("link"):
            linhas.append(f"Link: {item['link']}")
        linhas.append("")
    return "\n".join(linhas).strip()


def _estouro(valor: object) -> bool:
    return _limite_de_geracao(valor)


def _limite_de_geracao(valor: object) -> bool:
    texto = str(valor).lower().replace("_", "")
    return (
        "maximum token" in texto
        or "maxtoken" in texto
        or "token limit" in texto
        or "outputtoken" in texto
        or "context window" in texto
        or "contextwindow" in texto
    )


_ACHADO = re.compile(
    r"(encontr\w*|retorn\w*|ach(?:ou|ei)|localiz\w*|total(?:\s+de)?)"
    r"([^.\n]{0,40}?)"
    r"(\d{1,3}(?:\.\d{3})+|\d+)",
    re.I,
)


def _com_total(
    texto: str,
    total: int | None,
    mostradas: int,
    *,
    ampla: bool = False,
    decisoes: list[dict] | None = None,
    filtros: dict | None = None,
) -> str:
    """A quantidade é o total do tribunal. A lista devolvida pode ser só uma amostra."""
    if not isinstance(total, int) or mostradas <= 0 or (total == mostradas and not ampla):
        return _com_linha(texto, filtros or {})
    linhas = texto.split("\n")
    corte = next(
        (i for i, linha in enumerate(linhas) if _PROCESSO_CAMPO.match(linha.replace("**", ""))),
        len(linhas),
    )
    intro = [_trocar_contagem(linha, total, mostradas) for linha in linhas[:corte]]
    junto = "\n".join(intro)
    if ampla and not re.search(r"busca é ampla|pesquisa ampla", junto, re.I):
        termos = _termos_repetidos(decisoes or [], filtros or {})
        intro = [_frase_ampla(total, mostradas, termos), "", *intro]
    elif not _tem_total(junto, total):
        frase = f"A consulta encontrou {_milhar(total)} {'julgado' if total == 1 else 'julgados'}."
        if mostradas < total:
            if mostradas == 1:
                frase += " A decisão abaixo é uma amostra."
            else:
                frase += f" As {_milhar(mostradas)} decisões abaixo são uma amostra."
        intro = [frase, "", *intro]
    elif mostradas < total and not re.search(r"amostra", junto, re.I):
        intro = _acrescentar_amostra(intro, mostradas)
    return _com_linha("\n".join(intro + linhas[corte:]).strip(), filtros or {})


def _com_linha(texto: str, filtros: dict) -> str:
    """A consulta que valeu fica numa linha, antes das decisões."""
    linha = _linha_da_consulta(filtros)
    if not linha or linha in texto:
        return texto
    partes = texto.split("\n\n", 1)
    if partes and re.match(r"A busca é ampla|A consulta encontrou|Encontrei", partes[0]):
        if len(partes) == 1:
            return f"{partes[0]}\n\n{linha}"
        return f"{partes[0]}\n\n{linha}\n\n{partes[1]}"
    return f"{linha}\n\n{texto}" if texto else linha


def _linha_da_consulta(filtros: dict) -> str:
    if not isinstance(filtros, dict):
        return ""
    if not any(
        str(filtros.get(chave) or "").strip()
        for chave in ("ementa", "livre", "processo", "inicio", "classe", "classe_nome", "excluir_classe", "tribunal")
    ):
        return ""
    corte = str(filtros.get("tribunal") or _corte.get() or "TJSP")
    partes: list[str] = []
    ementa = str(filtros.get("ementa") or "").strip()
    if ementa:
        partes.append(f'ementa "{ementa}"')
    livre = str(filtros.get("livre") or "").strip()
    if livre:
        partes.append(f'expressão "{livre}"')
    processo = str(filtros.get("processo") or "").strip()
    if processo:
        partes.append(f"processo {processo}")
    inicio = str(filtros.get("inicio") or "").strip()
    fim = str(filtros.get("fim") or "").strip()
    if inicio and fim:
        quando = "juntada" if corte in _JUNTADA else "julgamento"
        partes.append(f"{quando} de {inicio} a {fim}")
    excluir = str(filtros.get("excluir_classe") or "").strip()
    classe = str(filtros.get("classe_nome") or "").strip()
    if not classe:
        bruto = str(filtros.get("classe") or "").strip()
        if bruto and not bruto.isdigit():
            classe = bruto
    if excluir:
        partes.append(f"a amostra deixa de fora a classe {excluir}")
    elif classe:
        partes.append(f"classe {classe}")
    else:
        partes.append("sem classe")
    pagina = str(filtros.get("pagina") or "1")
    partes.append(f"página {pagina}")
    linha = f"Consulta no {corte}: " + ", ".join(partes) + "."
    extras = list(_avisos.get())
    if excluir:
        extras.append("O total é o de todas as classes.")
    atual = ementa
    anterior = _anterior_ementa.get()
    if _variante_de_numero(anterior, atual):
        extras.append("Singular e plural são consultas diferentes.")
    avisos = [aviso for aviso in extras if aviso not in linha]
    if avisos:
        linha = f"{linha} {' '.join(avisos)}"
    return linha


def _variante_de_numero(antes: str, depois: str) -> bool:
    if not antes or not depois:
        return False
    if _sem_acento(antes) == _sem_acento(depois):
        return False
    return _radical(antes) == _radical(depois)


def _radical(texto: str) -> str:
    palavras = []
    for palavra in _sem_acento(texto).split():
        if palavra.endswith("oes") and len(palavra) > 4:
            palavra = palavra[:-3] + "ao"
        elif palavra.endswith("ais") and len(palavra) > 4:
            palavra = palavra[:-3] + "al"
        elif palavra.endswith("eis") and len(palavra) > 4:
            palavra = palavra[:-3] + "el"
        elif palavra.endswith("ns") and len(palavra) > 3:
            palavra = palavra[:-2] + "m"
        elif palavra.endswith("s") and not palavra.endswith("ss") and len(palavra) > 3:
            palavra = palavra[:-1]
        palavras.append(palavra)
    return " ".join(palavras)


def _frase_ampla(total: int, mostradas: int, termos: list[str]) -> str:
    julgados = "julgado" if total == 1 else "julgados"
    if mostradas >= total:
        frase = f"A busca é ampla. Encontrei {_milhar(total)} {julgados}."
    elif mostradas == 1:
        frase = (
            f"A busca é ampla. Encontrei {_milhar(total)} {julgados}, "
            "então a decisão abaixo é uma amostra."
        )
    else:
        frase = (
            f"A busca é ampla. Encontrei {_milhar(total)} {julgados}, "
            f"então as {_milhar(mostradas)} decisões abaixo são uma amostra."
        )
    if termos:
        exemplos = ", ".join(f'"{termo}"' for termo in termos)
        frase += f" Para restringir, um período, uma classe ou um termo mais específico ajudam, como {exemplos}."
    else:
        frase += " Para restringir, vale um período, uma classe ou uma expressão mais específica."
    return frase


def _trocar_contagem(linha: str, total: int, mostradas: int) -> str:
    def trocar(achado: re.Match[str]) -> str:
        valor = int(achado.group(3).replace(".", ""))
        if valor != mostradas or valor == total:
            return achado.group(0)
        return f"{achado.group(1)}{achado.group(2)}{_milhar(total)}"

    return _ACHADO.sub(trocar, linha)


def _tem_total(texto: str, total: int) -> bool:
    if _milhar(total) in texto:
        return True
    return re.search(rf"(?<!\d){total}(?!\d)", texto) is not None


def _acrescentar_amostra(linhas: list[str], mostradas: int) -> list[str]:
    if mostradas == 1:
        frase = "A decisão abaixo é uma amostra."
    else:
        frase = f"As {_milhar(mostradas)} decisões abaixo são uma amostra."
    for indice, linha in enumerate(linhas):
        if linha.strip():
            linhas.insert(indice + 1, frase)
            return linhas
    return [frase, *linhas]


def _milhar(valor: int) -> str:
    return f"{valor:,}".replace(",", ".")


def _garantir_ementas(linhas: list[str], decisoes: list[dict]) -> list[str]:
    """A ementa oficial de cada decisão entra na resposta. Ela não é omitida."""
    texto = "\n".join(linhas)
    faltantes: list[str] = []
    for item in decisoes:
        ementa = " ".join(str(item.get("ementa") or "").split())
        processo = str(item.get("processo") or "").strip()
        if not ementa or _ementa_presente(texto, ementa):
            continue
        indice = _indice_processo(linhas, processo)
        if indice is not None:
            linhas.insert(indice + 1, f"Ementa: {ementa}")
            texto = "\n".join(linhas)
            continue
        if processo:
            faltantes.append(f"Processo: {processo}")
        faltantes.append(f"Ementa: {ementa}")
        if item.get("classe"):
            faltantes.append(f"Classe: {item['classe']}")
        if item.get("orgao_julgador"):
            faltantes.append(f"Órgão Julgador: {item['orgao_julgador']}")
        if item.get("data_julgamento"):
            faltantes.append(f"Data do Julgamento: {item['data_julgamento']}")
        if item.get("link"):
            faltantes.append(f"Link: {item['link']}")
        faltantes.append("")
    if not faltantes:
        return linhas
    extra = "\n".join(faltantes).strip()
    junto = "\n".join(linhas).strip()
    titulo = re.search(r"(?im)^[ \t]*próximos passos\b", junto)
    if titulo is None:
        return f"{junto}\n\n{extra}".split("\n")
    antes = junto[: titulo.start()].rstrip()
    return f"{antes}\n\n{extra}\n\n{junto[titulo.start():].lstrip()}".split("\n")


def _ementa_presente(texto: str, ementa: str) -> bool:
    return ementa in " ".join(texto.split())


def _colocar_ementa(
    linhas: list[str],
    ementa: str,
    processo: str,
    oficiais: list[str],
) -> list[str]:
    """A ementa oficial fica na decisão citada. O que não foi citado não vai para o fim."""
    bloco = f"Ementa: {ementa}"
    indice = _indice_processo(linhas, processo)
    if indice is None:
        return linhas

    fim = _fim_da_decisao(linhas, indice, processo)
    novas: list[str] = []
    for i, linha in enumerate(linhas):
        if linha.strip().startswith("Ementa:") and (
            indice < i < fim or _descarta_ementa(_corpo_ementa(linha), ementa, oficiais)
        ):
            continue
        novas.append(linha)
        if i == indice:
            novas.append(bloco)
    return novas


def _indice_processo(linhas: list[str], processo: str) -> int | None:
    if not processo:
        return None
    for i, linha in enumerate(linhas):
        limpa = linha.replace("**", "")
        if _PROCESSO_CAMPO.match(limpa) and processo in limpa:
            return i
    if not _CNJ.search(processo):
        return None
    for i, linha in enumerate(linhas):
        limpa = linha.replace("**", "")
        if processo in limpa and not limpa.strip().lower().startswith("ementa:"):
            return i
    return None


def _fim_da_decisao(linhas: list[str], inicio: int, processo: str) -> int:
    for i in range(inicio + 1, len(linhas)):
        limpa = linhas[i].replace("**", "")
        if re.match(r"^\s*próximos passos\b", limpa, re.I):
            return i
        if _PROCESSO_CAMPO.match(limpa) and processo not in limpa:
            return i
        numeros = _CNJ.findall(limpa)
        if any(numero != processo for numero in numeros):
            return i
    return len(linhas)


def _descarta_ementa(corpo: str, ementa: str, oficiais: list[str]) -> bool:
    if not corpo or corpo == ementa:
        return True
    if corpo in oficiais:
        return False
    return corpo in ementa


def _corpo_ementa(linha: str) -> str:
    return " ".join(linha.strip().removeprefix("Ementa:").split())


def _sem_copia(linhas: list[str], ementa: str) -> list[str]:
    """Mantém a linha Ementa e tira o mesmo texto do restante da resposta."""
    chave = " ".join(ementa.split())
    palavras = chave.split()
    padrao = re.compile(r"\s+".join(re.escape(palavra) for palavra in palavras))
    viu = False
    novas: list[str] = []
    for linha in linhas:
        limpa = linha.strip()
        if limpa.startswith("Ementa:"):
            corpo = _corpo_ementa(limpa)
            if corpo == chave:
                if viu:
                    continue
                viu = True
                novas.append(f"Ementa: {chave}")
                continue
            novas.append(f"Ementa: {corpo}")
            continue
        normalizada = " ".join(limpa.split())
        if len(normalizada) >= 80 and normalizada in chave:
            continue
        if len(palavras) >= 3 and padrao.search(linha):
            resto = re.sub(r"\s+", " ", padrao.sub(" ", linha)).strip(" ,;.:-–—")
            if resto:
                novas.append(resto)
            continue
        novas.append(linha)
    return novas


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
