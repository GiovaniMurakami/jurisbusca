"""OAuth do MCP. O Claude no site entra com a conta, sem colar o token."""

from __future__ import annotations

import base64
import hashlib
import html
import ipaddress
import json
import os
import secrets
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

from tjsp_cjsg.casos_de_uso.apoio import epoca
from tjsp_cjsg.casos_de_uso.conta.conexao import _url_publica
from tjsp_cjsg.casos_de_uso.conta.cookie import cookie_header, read_cookie
from tjsp_cjsg.casos_de_uso.conta.apoio import digest
from tjsp_cjsg.dominio.entidade.termos import aceito
from tjsp_cjsg.dominio.erros import AuthError
from tjsp_cjsg.helpers.seguranca import cabecalhos
from tjsp_cjsg.store import get_store

_HORAS = 8
_DIAS_REFRESH = 90
_MINUTOS_CODIGO = 5


class _SemRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("redirect")


def caminho(path: str) -> bool:
    return path.startswith("/.well-known/oauth-") or path.startswith("/.well-known/openid-configuration") or path.startswith("/oauth/")


def cabecalho_autenticacao() -> str:
    meta = f"{_emissor()}/.well-known/oauth-protected-resource/mcp"
    return f'Bearer realm="jurisbusca", resource_metadata="{meta}"'


def atender(event: dict, method: str, path: str) -> dict:
    if path in {
        "/.well-known/oauth-protected-resource",
        "/.well-known/oauth-protected-resource/mcp",
    }:
        return _json(200, _recurso())
    if path in {
        "/.well-known/oauth-authorization-server",
        "/.well-known/oauth-authorization-server/mcp",
        "/.well-known/openid-configuration",
    }:
        return _json(200, _servidor())
    if path == "/oauth/register" and method == "POST":
        return _registrar(_corpo_json(event))
    if path == "/oauth/authorize" and method == "GET":
        return _pagina(event, _consulta(event), "")
    if path == "/oauth/authorize" and method == "POST":
        return _autorizar(event, _formulario(event))
    if path == "/oauth/token" and method == "POST":
        return _token(_formulario(event))
    return _json(404, {"erro": "Caminho não encontrado."})


def _emissor() -> str:
    url = _url_publica()
    if url.endswith("/mcp"):
        return url[: -len("/mcp")]
    return url


def _recurso() -> dict:
    return {
        "resource": _url_publica(),
        "authorization_servers": [_emissor()],
        "scopes_supported": ["jurisbusca"],
        "bearer_methods_supported": ["header"],
    }


def _servidor() -> dict:
    base = _emissor()
    return {
        "issuer": base,
        "authorization_endpoint": f"{base}/oauth/authorize",
        "token_endpoint": f"{base}/oauth/token",
        "registration_endpoint": f"{base}/oauth/register",
        "response_types_supported": ["code"],
        "grant_types_supported": ["authorization_code", "refresh_token"],
        "code_challenge_methods_supported": ["S256"],
        "token_endpoint_auth_methods_supported": ["none"],
        "client_id_metadata_document_supported": True,
        "scopes_supported": ["jurisbusca", "offline_access"],
    }


def _registrar(corpo: dict) -> dict:
    """Guarda só os redirects https e loopback. O Cursor manda também um esquema próprio, que fica de fora."""
    pedidos = [str(item).strip() for item in corpo.get("redirect_uris") or [] if str(item).strip()]
    uris = [item for item in pedidos if _uri_registravel(item)]
    if not uris:
        return _oauth_erro(400, "invalid_redirect_uri", "O redirect precisa ser https ou loopback.")
    client_id = secrets.token_urlsafe(24)
    nome = str(corpo.get("client_name") or "Claude")[:80]
    get_store().put(
        {
            "pk": f"OAUTH#{digest(client_id)}",
            "sk": "CLIENT",
            "client_id": client_id,
            "client_name": nome,
            "redirect_uris": uris,
            "ttl": epoca() + 365 * 24 * 60 * 60,
        }
    )
    return _json(
        201,
        {
            "client_id": client_id,
            "client_name": nome,
            "redirect_uris": uris,
            "token_endpoint_auth_method": "none",
            "grant_types": ["authorization_code", "refresh_token"],
            "response_types": ["code"],
        },
    )


def _pagina(event: dict, pedido: dict, aviso: str, *, email: str = "", cookie: str = "") -> dict:
    cliente = _cliente(pedido.get("client_id", ""))
    if cliente is None:
        return _html(400, _documento("Cliente desconhecido", "<p>Esse cliente não está registrado.</p>"))
    destino = pedido.get("redirect_uri", "")
    if not _aceita(destino, cliente["redirect_uris"]):
        return _html(400, _documento("Redirect recusado", "<p>O endereço de volta não está registrado.</p>"))
    if pedido.get("code_challenge_method") != "S256" or len(pedido.get("code_challenge", "")) < 43:
        return _html(400, _documento("PKCE", "<p>A autorização precisa do desafio S256.</p>"))
    conta = email or _email_da_sessao(event)
    return _html(200, _formulario_html(pedido, cliente, conta, aviso, _pede_termos(conta)), cookie)


def _autorizar(event: dict, pedido: dict) -> dict:
    cliente = _cliente(pedido.get("client_id", ""))
    destino = pedido.get("redirect_uri", "")
    if cliente is None or not _aceita(destino, cliente["redirect_uris"]):
        return _html(400, _documento("Redirect recusado", "<p>O endereço de volta não está registrado.</p>"))
    if pedido.get("response_type") not in {"", "code"}:
        return _voltar(destino, {"error": "unsupported_response_type", "state": pedido.get("state", "")})
    email = _email_da_sessao(event)
    cookie = ""
    if pedido.get("email") and pedido.get("password"):
        try:
            from tjsp_cjsg.casos_de_uso.conta.entrar import Entrar

            sessao = Entrar.criar(get_store()).executar(pedido["email"], pedido["password"])
        except (AuthError, ValueError) as exc:
            return _pagina(event, pedido, str(exc))
        email = pedido["email"].strip().lower()
        cookie = cookie_header(sessao, secure=os.environ.get("COOKIE_SECURE", "true") != "false")
    if not email:
        return _pagina(event, pedido, "Entre para autorizar.")
    from tjsp_cjsg.composicao import casos

    if _pede_termos(email):
        if pedido.get("aceite") == "true":
            casos.aceitar_termos().executar(email)
        else:
            return _pagina(
                event,
                pedido,
                "Aceite os termos e a política de privacidade para autorizar.",
                email=email,
                cookie=cookie,
            )
    try:
        casos.exigir_senha_nova().executar(email)
        casos.exigir_mensagem().executar(email)
    except AuthError as exc:
        return _html(exc.status, _documento("Conta", f"<p>{html.escape(str(exc))}</p>"), cookie)
    codigo = secrets.token_urlsafe(32)
    get_store().put(
        {
            "pk": f"CODE#{digest(codigo)}",
            "sk": "CODE",
            "email": email,
            "client_id": pedido.get("client_id", ""),
            "redirect_uri": destino,
            "challenge": pedido.get("code_challenge", ""),
            "ttl": epoca() + _MINUTOS_CODIGO * 60,
        }
    )
    query = {"code": codigo, **({"state": pedido["state"]} if pedido.get("state") else {})}
    return _voltar(destino, query, cookie)


def _token(pedido: dict) -> dict:
    tipo = pedido.get("grant_type", "")
    if tipo == "authorization_code":
        return _trocar_codigo(pedido)
    if tipo == "refresh_token":
        return _renovar(pedido)
    return _oauth_erro(400, "unsupported_grant_type", "Use authorization_code ou refresh_token.")


def _trocar_codigo(pedido: dict) -> dict:
    codigo = pedido.get("code", "")
    item = get_store().get(f"CODE#{digest(codigo)}", "CODE") if codigo else None
    if item is None or int(item.get("ttl", 0)) < epoca():
        return _oauth_erro(400, "invalid_grant", "O código expirou.")
    if item.get("client_id") != pedido.get("client_id") or item.get("redirect_uri") != pedido.get("redirect_uri"):
        return _oauth_erro(400, "invalid_grant", "O cliente não confere.")
    if _s256(pedido.get("code_verifier", "")) != item.get("challenge"):
        return _oauth_erro(400, "invalid_grant", "O verificador não confere.")
    get_store().delete(f"CODE#{digest(codigo)}", "CODE")
    return _emitir(str(item["email"]), str(item["client_id"]))


def _renovar(pedido: dict) -> dict:
    atual = pedido.get("refresh_token", "")
    item = get_store().get(f"RFR#{digest(atual)}", "RFR") if atual else None
    if item is None or int(item.get("ttl", 0)) < epoca() or item.get("client_id") != pedido.get("client_id"):
        return _oauth_erro(400, "invalid_grant", "O refresh não vale mais.")
    if _pede_termos(str(item["email"])):
        return _oauth_erro(400, "invalid_grant", "Aceite os termos e a política de privacidade na autorização.")
    get_store().delete(f"RFR#{digest(atual)}", "RFR")
    chave = str(item.get("access") or "")
    if chave:
        get_store().delete(f"CONN#{chave}", "CONN")
        get_store().delete(f"USER#{item['email']}", f"OAUTH#{chave}")
    return _emitir(str(item["email"]), str(item["client_id"]))


def _emitir(email: str, client_id: str) -> dict:
    acesso = secrets.token_urlsafe(32)
    refresh = secrets.token_urlsafe(32)
    chave = digest(acesso)
    refresh_chave = digest(refresh)
    expira = epoca() + _HORAS * 60 * 60
    fim = epoca() + _DIAS_REFRESH * 24 * 60 * 60
    loja = get_store()
    loja.put({"pk": f"CONN#{chave}", "sk": "CONN", "email": email, "ttl": expira})
    loja.put(
        {
            "pk": f"USER#{email}",
            "sk": f"OAUTH#{chave}",
            "chave": chave,
            "refresh": refresh_chave,
            "ttl": fim,
        }
    )
    loja.put(
        {
            "pk": f"RFR#{refresh_chave}",
            "sk": "RFR",
            "email": email,
            "client_id": client_id,
            "access": chave,
            "ttl": fim,
        }
    )
    return _json(
        200,
        {
            "access_token": acesso,
            "token_type": "Bearer",
            "expires_in": _HORAS * 60 * 60,
            "refresh_token": refresh,
            "scope": "jurisbusca",
        },
    )


def _cliente(client_id: str) -> dict | None:
    if not client_id:
        return None
    if client_id.startswith("https://"):
        return _cimd(client_id)
    item = get_store().get(f"OAUTH#{digest(client_id)}", "CLIENT")
    if item is None or int(item.get("ttl", 0)) < epoca():
        return None
    return {"client_name": item.get("client_name") or "Claude", "redirect_uris": list(item.get("redirect_uris") or [])}


def _cimd(url: str) -> dict | None:
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname or not _host_publico(parsed.hostname):
        return None
    try:
        request = Request(url, headers={"accept": "application/json", "user-agent": "jurisbusca-oauth"})
        with build_opener(_SemRedirect).open(request, timeout=3) as response:
            bruto = response.read(65536)
        documento = json.loads(bruto.decode())
    except (OSError, ValueError):
        return None
    if not isinstance(documento, dict):
        return None
    if documento.get("client_id") not in {None, "", url}:
        return None
    uris = [str(item) for item in documento.get("redirect_uris") or []]
    if not uris:
        return None
    return {"client_name": str(documento.get("client_name") or "Claude")[:80], "redirect_uris": uris}


def _host_publico(host: str) -> bool:
    nome = host.lower().rstrip(".")
    if nome in {"localhost", "metadata.google.internal"} or nome.endswith(".local") or nome.endswith(".internal"):
        return False
    try:
        endereco = ipaddress.ip_address(nome)
    except ValueError:
        return True
    return bool(endereco.is_global)


def _aceita(destino: str, registrados: list[str]) -> bool:
    if not destino or not _uri_registravel(destino):
        return False
    if destino in registrados:
        return True
    pedido = urlparse(destino)
    if pedido.scheme != "http" or pedido.hostname not in {"localhost", "127.0.0.1"}:
        return False
    for item in registrados:
        base = urlparse(item)
        if base.scheme == "http" and base.hostname == pedido.hostname and base.path == pedido.path:
            return True
    return False


def _uri_registravel(destino: str) -> bool:
    parsed = urlparse(destino)
    if parsed.scheme == "https" and parsed.hostname:
        return True
    return parsed.scheme == "http" and parsed.hostname in {"localhost", "127.0.0.1"}


def _s256(verifier: str) -> str:
    if not 43 <= len(verifier) <= 128:
        return ""
    digestivo = hashlib.sha256(verifier.encode()).digest()
    return base64.urlsafe_b64encode(digestivo).rstrip(b"=").decode()


def _email_da_sessao(event: dict) -> str:
    from tjsp_cjsg.composicao import casos

    token = read_cookie(event)
    if not token:
        return ""
    return casos.identificar_sessao().executar(token) or ""


def _consulta(event: dict) -> dict:
    bruto = event.get("queryStringParameters") or {}
    if not bruto and event.get("rawQueryString"):
        bruto = {chave: valor[-1] if isinstance(valor, list) else valor for chave, valor in parse_qs(event["rawQueryString"]).items()}
    return {str(chave): str(valor) for chave, valor in bruto.items()}


def _formulario(event: dict) -> dict:
    raw = event.get("body") or ""
    if event.get("isBase64Encoded") and raw:
        raw = base64.b64decode(raw).decode("utf-8")
    pares = parse_qs(str(raw), keep_blank_values=True)
    return {chave: valores[-1] for chave, valores in pares.items()}


def _corpo_json(event: dict) -> dict:
    raw = event.get("body") or ""
    if event.get("isBase64Encoded") and raw:
        raw = base64.b64decode(raw).decode("utf-8")
    try:
        corpo = json.loads(raw or "{}")
    except json.JSONDecodeError:
        return {}
    return corpo if isinstance(corpo, dict) else {}


def _pede_termos(email: str) -> bool:
    return bool(email) and not aceito(get_store().get(f"USER#{email}", "PROFILE"))


def _site() -> str:
    site = os.environ.get("SITE_URL", "").rstrip("/")
    if site:
        return site
    if "homolog" in _emissor():
        return "https://homolog.jurisbusca.com.br"
    return "https://www.jurisbusca.com.br"


def _formulario_html(pedido: dict, cliente: dict, email: str, aviso: str, pede_termos: bool) -> str:
    ocultos = "".join(
        f'<input type="hidden" name="{html.escape(chave)}" value="{html.escape(pedido.get(chave, ""))}">'
        for chave in ("response_type", "client_id", "redirect_uri", "code_challenge", "code_challenge_method", "state", "scope", "resource")
    )
    nome = html.escape(str(cliente.get("client_name") or "Claude"))
    host = html.escape(urlparse(pedido.get("redirect_uri", "")).hostname or "")
    alerta = f'<p class="erro">{html.escape(aviso)}</p>' if aviso else ""
    if email:
        conta = f"<p>A conta <strong>{html.escape(email)}</strong> vai autorizar {nome}. A volta é para {host}.</p>"
        campos = ""
        botao = "Autorizar"
    else:
        conta = f"<p>{nome} pede acesso a esta conta. A volta é para {host}.</p>"
        campos = (
            '<label>E-mail<input name="email" type="email" autocomplete="username" required></label>'
            '<label>Senha<input name="password" type="password" autocomplete="current-password" required></label>'
        )
        botao = "Entrar e autorizar"
    aceite = ""
    if pede_termos:
        site = html.escape(_site())
        aceite = (
            '<label class="aceite"><input name="aceite" type="checkbox" value="true" required>'
            f'<span>Li e aceito os <a href="{site}/termos">termos de uso</a> e a '
            f'<a href="{site}/privacidade">política de privacidade</a>.</span></label>'
        )
        if email:
            botao = "Aceitar e autorizar"
    return _documento(
        "Autorizar",
        f"{alerta}{conta}<form method=\"post\" action=\"{_emissor()}/oauth/authorize\">{ocultos}{campos}{aceite}"
        f"<button type=\"submit\">{botao}</button></form>",
    )


def _documento(titulo: str, miolo: str) -> str:
    return (
        "<!doctype html><html lang=\"pt-BR\"><meta charset=\"utf-8\">"
        f"<title>{html.escape(titulo)}</title>"
        "<style>body{font:16px/1.45 -apple-system,sans-serif;margin:48px auto;max-width:420px;color:#1d1d1f;background:#fff}"
        "label{display:grid;gap:6px;margin:12px 0}input,button{font:inherit;padding:10px 12px;border-radius:10px}"
        "button{background:#007aff;color:#fff;border:0} .erro{color:#ff3b30}"
        "label.aceite{display:flex;gap:8px;align-items:flex-start} label.aceite input{margin-top:4px}</style>"
        f"<h1>{html.escape(titulo)}</h1>{miolo}"
    )


def _voltar(destino: str, query: dict, cookie: str = "") -> dict:
    partes = urlparse(destino)
    atuais = dict(parse_qs(partes.query, keep_blank_values=True))
    atuais.update({chave: valor for chave, valor in query.items() if valor})
    plano = {chave: valores if isinstance(valores, str) else valores[-1] for chave, valores in atuais.items()}
    url = urlunparse(partes._replace(query=urlencode(plano)))
    resposta = _json(302, "")
    resposta["headers"]["location"] = url
    if cookie:
        resposta["cookies"] = [cookie]
    return resposta


def _oauth_erro(status: int, codigo: str, descricao: str) -> dict:
    return _json(status, {"error": codigo, "error_description": descricao})


def _json(status: int, body) -> dict:
    headers = cabecalhos()
    headers["content-type"] = "application/json; charset=utf-8"
    if status == 200 and isinstance(body, str):
        headers["content-type"] = "text/html; charset=utf-8"
    resposta = {"statusCode": status, "headers": headers, "body": body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)}
    if status == 302:
        resposta["body"] = ""
    if isinstance(body, str) and status == 200 and body.startswith("<!"):
        headers["content-type"] = "text/html; charset=utf-8"
    return resposta


def _html(status: int, documento: str, cookie: str = "") -> dict:
    headers = cabecalhos()
    headers["content-type"] = "text/html; charset=utf-8"
    headers["content-security-policy"] = headers["content-security-policy"].replace(
        "form-action 'self'",
        "form-action *",
    )
    resposta = {"statusCode": status, "headers": headers, "body": documento}
    if cookie:
        resposta["cookies"] = [cookie]
    return resposta
