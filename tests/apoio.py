"""Conta, sessão e chamadas à função de chat, para os testes que passam pela API."""

import base64
import hashlib
import json
from urllib.parse import parse_qs, urlencode, urlparse

from tjsp_cjsg.billing import conceder_plano
from tjsp_cjsg.chat import handler
from tjsp_cjsg.infra.ses.correio import memoria


def pedir(method: str, path: str, body: dict | None = None, cookie: str = "") -> dict:
    event = {
        "requestContext": {"http": {"method": method, "path": path}},
        "headers": {"cookie": f"tjsp_sessao={cookie}"} if cookie else {},
        "body": "" if body is None else json.dumps(body),
    }
    return handler(event, None)


def token_do_cookie(cookie: str) -> str:
    return cookie.split(";", 1)[0].split("=", 1)[1]


def token_do_email() -> str:
    return memoria().ultimo_token()


def criar_conta(email: str) -> str:
    """Conta confirmada, com aceite dos termos e plano Teste até 2099. Devolve o token da sessão."""
    criado = pedir("POST", "/signup", {"email": email, "password": "senha-forte", "aceite": True})
    assert criado["statusCode"] == 201
    token = token_do_cookie(pedir("POST", "/confirmar", {"token": token_do_email()})["cookies"][0])
    conceder_plano(
        email,
        "teste",
        customer_id="cus",
        subscription_id="sub",
        periodo_fim="2099-01-01T00:00:00+00:00",
    )
    return token


def acesso_pelo_login(email: str) -> str:
    """O access token que a IA recebe depois do login por OAuth."""
    volta = "http://localhost:8787/callback"
    verificador = "v" * 48
    desafio = base64.urlsafe_b64encode(hashlib.sha256(verificador.encode()).digest()).rstrip(b"=").decode()

    def chamar(caminho: str, corpo: str, tipo: str) -> dict:
        return handler(
            {
                "requestContext": {"http": {"method": "POST", "path": caminho}},
                "headers": {"content-type": tipo},
                "body": corpo,
            },
            None,
        )

    registro = json.loads(
        chamar("/oauth/register", json.dumps({"client_name": "Cursor", "redirect_uris": [volta]}), "application/json")["body"]
    )
    autorizacao = chamar(
        "/oauth/authorize",
        urlencode(
            {
                "response_type": "code",
                "client_id": registro["client_id"],
                "redirect_uri": volta,
                "code_challenge": desafio,
                "code_challenge_method": "S256",
                "email": email,
                "password": "senha-forte",
            }
        ),
        "application/x-www-form-urlencoded",
    )
    codigo = parse_qs(urlparse(autorizacao["headers"]["location"]).query)["code"][0]
    troca = chamar(
        "/oauth/token",
        urlencode(
            {
                "grant_type": "authorization_code",
                "code": codigo,
                "redirect_uri": volta,
                "client_id": registro["client_id"],
                "code_verifier": verificador,
            }
        ),
        "application/x-www-form-urlencoded",
    )
    return json.loads(troca["body"])["access_token"]
