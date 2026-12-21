#!/usr/bin/env python3
"""Cria Entrada, Profissional e Escritório na conta Stripe e arquiva Pro, Premium e Teste.

Entrada: R$ 39 por mês, 100 mensagens e conexão com uma IA. Profissional: R$ 99 por mês, 400 mensagens.
Escritório: R$ 89 por usuário por mês, a quantidade é a de usuários.
Lê STRIPE_SECRET_KEY do ambiente ou de um arquivo .env na raiz. Imprime só
os ids dos preços. A chave não aparece na saída. Quem já assinou um preço
arquivado segue com a assinatura; o preço só sai da venda.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OFERTA = (
    {
        "lookup": "jurisbusca_entrada",
        "nome": "JurisBusca — Entrada",
        "descricao": "100 mensagens por mês e conexão com uma IA para pesquisar jurisprudência de segundo grau.",
        "plano": "entrada",
        "centavos": "3900",
        "apelido": "Entrada",
    },
    {
        "lookup": "jurisbusca_profissional",
        "nome": "JurisBusca — Profissional",
        "descricao": "400 mensagens por mês, conexão com uma IA e petição anexada.",
        "plano": "profissional",
        "centavos": "9900",
        "apelido": "Profissional",
    },
    {
        "lookup": "jurisbusca_escritorio",
        "nome": "JurisBusca — Escritório",
        "descricao": "Por usuário: 350 mensagens por mês somadas na franquia do escritório.",
        "plano": "escritorio",
        "centavos": "8900",
        "apelido": "Escritório",
    },
)
ARQUIVAR = ("jurisbusca_teste", "assessor_teste", "jurisbusca_pro", "jurisbusca_premium")


def main() -> None:
    _carregar_env(ROOT / ".env")
    key = os.environ.get("STRIPE_SECRET_KEY", "")
    if not key:
        raise SystemExit("Defina STRIPE_SECRET_KEY no ambiente ou no arquivo .env da raiz.")
    for plano in OFERTA:
        print(f"{plano['plano']} {_preco(key, plano)}")
    for lookup in ARQUIVAR:
        _arquivar(key, lookup)


def _preco(key: str, plano: dict) -> str:
    found = _stripe(key, "GET", "/prices?" + urllib.parse.urlencode({
        "lookup_keys[]": plano["lookup"],
        "active": "true",
        "limit": "1",
    }))
    data = found.get("data") if isinstance(found.get("data"), list) else []
    if data and isinstance(data[0], dict) and data[0].get("id"):
        return str(data[0]["id"])
    product = _stripe(key, "POST", "/products", {
        "name": plano["nome"],
        "description": plano["descricao"],
        "metadata[plano]": plano["plano"],
    })
    price = _stripe(key, "POST", "/prices", {
        "product": product["id"],
        "unit_amount": plano["centavos"],
        "currency": "brl",
        "recurring[interval]": "month",
        "lookup_key": plano["lookup"],
        "nickname": plano["apelido"],
        "metadata[plano]": plano["plano"],
    })
    return str(price["id"])


def _arquivar(key: str, lookup: str) -> None:
    found = _stripe(key, "GET", "/prices?" + urllib.parse.urlencode({
        "lookup_keys[]": lookup,
        "active": "true",
        "limit": "1",
    }))
    data = found.get("data") if isinstance(found.get("data"), list) else []
    if not data or not isinstance(data[0], dict) or not data[0].get("id"):
        return
    _stripe(key, "POST", f"/prices/{data[0]['id']}", {"active": "false"})


def _carregar_env(path: Path) -> None:
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        text = line.strip()
        if not text or text.startswith("#") or "=" not in text:
            continue
        name, value = text.split("=", 1)
        os.environ.setdefault(name.strip(), value.strip().strip("'\""))


def _stripe(key: str, method: str, path: str, form: dict | None = None) -> dict:
    data = None if form is None else urllib.parse.urlencode(form).encode()
    request = urllib.request.Request(
        f"https://api.stripe.com/v1{path}",
        data=data,
        method=method,
        headers={"Authorization": f"Bearer {key}"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            body = json.loads(response.read().decode())
    except urllib.error.HTTPError as exc:
        message = exc.read().decode()
        try:
            message = json.loads(message)["error"]["message"]
        except (json.JSONDecodeError, KeyError, TypeError):
            message = exc.reason
        raise SystemExit(str(message)) from None
    if not isinstance(body, dict):
        raise SystemExit("A resposta do Stripe não é um objeto.")
    return body


if __name__ == "__main__":
    sys.exit(main())
