"""E2E na função de chat de homologação.

Não entra no pytest da suíte. Roda com `pytest -m e2e`.
ASSESSOR_E2E_EMAIL e ASSESSOR_E2E_SENHA vêm do ambiente ou do .env.
"""

import json
import os
import urllib.error
import urllib.request
from http.cookiejar import CookieJar
from pathlib import Path

import pytest

from tjsp_cjsg.casos_de_uso.consulta.resposta import _FECHAMENTO

BLOCO = _FECHAMENTO

pytestmark = pytest.mark.e2e

HOMOLOG = os.environ.get(
    "ASSESSOR_E2E_URL",
    "https://dmi5slbphzus6s5i6euxu5cpxa0eltlo.lambda-url.us-east-1.on.aws",
).rstrip("/")
ORIGEM = "https://homolog.d34vbamn1fgnay.amplifyapp.com"
PROCESSO = "1500179-98.2026.8.26.0404"


def _carregar_env() -> None:
    arquivo = Path(__file__).resolve().parents[1] / ".env"
    if not arquivo.is_file():
        return
    for linha in arquivo.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        chave, valor = linha.split("=", 1)
        os.environ.setdefault(chave.strip(), valor.strip())


def _credenciais() -> tuple[str, str]:
    _carregar_env()
    email = os.environ.get("ASSESSOR_E2E_EMAIL", "").strip()
    senha = os.environ.get("ASSESSOR_E2E_SENHA", "")
    if not email or not senha:
        pytest.skip("Defina ASSESSOR_E2E_EMAIL e ASSESSOR_E2E_SENHA para o e2e de homologação.")
    return email, senha


class _Cliente:
    def __init__(self) -> None:
        self._opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))

    def chamar(self, method: str, path: str, body: dict | None = None, timeout: int = 30) -> tuple[int, dict]:
        data = None if body is None else json.dumps(body).encode()
        pedido = urllib.request.Request(
            f"{HOMOLOG}{path}",
            data=data,
            method=method,
            headers={
                "accept": "application/json",
                "content-type": "application/json",
                "origin": ORIGEM,
            },
        )
        try:
            with self._opener.open(pedido, timeout=timeout) as resposta:
                bruto = resposta.read().decode()
                return resposta.status, json.loads(bruto) if bruto else {}
        except urllib.error.HTTPError as exc:
            bruto = exc.read().decode()
            try:
                carga = json.loads(bruto) if bruto else {}
            except json.JSONDecodeError:
                carga = {"erro": bruto[:200]}
            return exc.code, carga


def test_homolog_rejects_a_conversation_without_a_session():
    status, corpo = _Cliente().chamar("GET", "/me")

    assert status == 401
    assert "Entre" in str(corpo.get("erro") or "")


def test_homolog_login_opens_the_account():
    email, senha = _credenciais()
    cliente = _Cliente()

    status, corpo = cliente.chamar("POST", "/login", {"email": email, "password": senha})
    conta, perfil = cliente.chamar("GET", "/me")

    assert status == 200
    assert corpo["email"] == email
    assert conta == 200
    assert perfil["email"] == email
    assert perfil["assinatura"]["id"] in {"teste", "bypass"}
    assert perfil["assinatura"]["ilimitado"] is True


def test_homolog_process_answer_keeps_the_conversation():
    email, senha = _credenciais()
    cliente = _Cliente()
    status, _corpo = cliente.chamar("POST", "/login", {"email": email, "password": senha})
    assert status == 200
    criada, conversa = cliente.chamar("POST", "/conversations")
    assert criada == 201, conversa
    conversa_id = conversa["id"]
    try:
        enviada, fio = cliente.chamar(
            "POST",
            f"/conversations/{conversa_id}/messages",
            {"pergunta": PROCESSO, "tribunal": "TJSP"},
            timeout=170,
        )
        assert enviada == 200, fio.get("erro")
        respostas = [item["texto"] for item in fio["mensagens"] if item["papel"] == "assistant"]
        assert respostas
        texto = respostas[-1]
        assert f"Processo: {PROCESSO}" in texto or PROCESSO in texto
        assert "Ementa:" in texto
        assert "getArquivo.do" in texto
        assert "cdForo=" in texto
        assert "casChecked=true" in texto
        assert texto.rstrip().endswith(BLOCO) or BLOCO in texto
        assert texto.index("Próximos passos") > texto.index("Ementa:")
        assert texto.count("Próximos passos") == 1
    finally:
        cliente.chamar("DELETE", f"/conversations/{conversa_id}")
