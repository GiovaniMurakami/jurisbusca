#!/usr/bin/env python3
import os
from pathlib import Path

import aws_cdk as cdk

from stack import TjspJurisprudenciaStack


def _carregar_env(path: Path) -> None:
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        text = line.strip()
        if not text or text.startswith("#") or "=" not in text:
            continue
        name, value = text.split("=", 1)
        os.environ.setdefault(name.strip(), value.strip().strip("'\""))


_carregar_env(Path(__file__).resolve().parent.parent / ".env")

def _env() -> cdk.Environment:
    return cdk.Environment(
        account=os.environ.get("CDK_DEFAULT_ACCOUNT"),
        region=os.environ.get("CDK_DEFAULT_REGION", "us-east-1"),
    )


app = cdk.App()
TjspJurisprudenciaStack(
    app,
    "TjspJurisprudencia",
    stage="production",
    env=_env(),
    description="Agente de consulta de jurisprudência de segundo grau do TJSP.",
)
TjspJurisprudenciaStack(
    app,
    "TjspJurisprudenciaHomolog",
    stage="homolog",
    env=_env(),
    description="Homologação do agente de consulta de jurisprudência do TJSP.",
)
app.synth()
