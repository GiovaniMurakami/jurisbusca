#!/usr/bin/env python3
"""Cria Pro e Premium na conta Stripe e arquiva o preço do Teste.

Pro: R$ 79 por mês, 300 mensagens. Premium: R$ 149 por mês, sem limite.
Lê STRIPE_SECRET_KEY do ambiente ou de um arquivo .env na raiz. Imprime só
os ids dos preços. A chave não aparece na saída.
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
        "lookup": "jurisbusca_pro",
        "nome": "JurisBusca — Pro",
        "descricao": "300 mensagens por mês para pesquisar jurisprudência de segundo grau.",
        "plano": "pro",
        "centavos": "7900",
        "apelido": "Pro",
    },
    {
        "lookup": "jurisbusca_premium",
        "nome": "JurisBusca — Premium",
        "descricao": "Mensagens ilimitadas para pesquisar jurisprudência de segundo grau.",
        "plano": "premium",
        "centavos": "14900",
        "apelido": "Premium",
    },
)
ARQUIVAR = ("jurisbusca_teste", "assessor_teste")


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
