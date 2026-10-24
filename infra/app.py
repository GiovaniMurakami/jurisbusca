#!/usr/bin/env python3
import os

import aws_cdk as cdk

from stack import TjspJurisprudenciaStack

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
