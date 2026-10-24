#!/usr/bin/env python3
"""Cria o plano Teste na conta Stripe: R$ 1 por mês, mensagens ilimitadas.

Lê STRIPE_SECRET_KEY do ambiente ou de um arquivo .env na raiz. Imprime só o
id do preço. A chave não aparece na saída.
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
LOOKUP = "assessor_teste"


def main() -> None:
    _carregar_env(ROOT / ".env")
    key = os.environ.get("STRIPE_SECRET_KEY", "")
    if not key:
        raise SystemExit("Defina STRIPE_SECRET_KEY no ambiente ou no arquivo .env da raiz.")
    found = _stripe(key, "GET", "/prices?" + urllib.parse.urlencode({
        "lookup_keys[]": LOOKUP,
        "active": "true",
        "limit": "1",
    }))
    data = found.get("data") if isinstance(found.get("data"), list) else []
    if data and isinstance(data[0], dict) and data[0].get("id"):
        print(data[0]["id"])
        return
    product = _stripe(key, "POST", "/products", {
        "name": "Assessor — Teste",
        "description": "Mensagens ilimitadas para experimentar o Assessor.",
        "metadata[plano]": "teste",
    })
    price = _stripe(key, "POST", "/prices", {
        "product": product["id"],
        "unit_amount": "100",
        "currency": "brl",
        "recurring[interval]": "month",
        "lookup_key": LOOKUP,
        "nickname": "Teste",
        "metadata[plano]": "teste",
    })
    print(price["id"])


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
