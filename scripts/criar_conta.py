#!/usr/bin/env python3
"""Cria uma conta com senha provisória na tabela do estágio. A pessoa troca a senha no primeiro login.

Uso: python scripts/criar_conta.py email@dominio --estagio production [--bypass]

A senha vem de CONTA_SENHA ou é pedida no terminal, e não aparece na saída. As
credenciais da AWS são as do profile em uso. --bypass grava o plano Bypass, com
franquia ilimitada até 2099; o Stripe não substitui esse plano.
"""

from __future__ import annotations

import argparse
import getpass
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from tjsp_cjsg.casos_de_uso.conta.criar_conta_provisoria import CriarContaProvisoria  # noqa: E402
from tjsp_cjsg.dominio.erros import AuthError  # noqa: E402
from tjsp_cjsg.infra.dynamodb.repositorio import DynamoStore  # noqa: E402

TABELAS = {"production": "tjsp-jurisprudencia", "homolog": "tjsp-jurisprudencia-homolog"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("email")
    parser.add_argument("--estagio", choices=sorted(TABELAS), required=True)
    parser.add_argument("--bypass", action="store_true")
    args = parser.parse_args()
    senha = os.environ.get("CONTA_SENHA") or getpass.getpass("Senha provisória: ")
    try:
        email = CriarContaProvisoria.criar(DynamoStore(TABELAS[args.estagio])).executar(
            args.email, senha, bypass=args.bypass
        )
    except AuthError as exc:
        print(f"Não criei a conta: {exc}", file=sys.stderr)
        return 1
    plano = " com o plano Bypass" if args.bypass else ""
    print(f"Conta {email} criada em {args.estagio}{plano}. A senha troca no primeiro login.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
