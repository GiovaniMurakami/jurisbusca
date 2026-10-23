#!/usr/bin/env python3
import os

import aws_cdk as cdk

from stack import TjspJurisprudenciaStack

app = cdk.App()
TjspJurisprudenciaStack(
    app,
    "TjspJurisprudencia",
    env=cdk.Environment(
        account=os.environ.get("CDK_DEFAULT_ACCOUNT"),
        region=os.environ.get("CDK_DEFAULT_REGION", "us-east-1"),
    ),
    description="Agente de consulta de jurisprudência de segundo grau do TJSP.",
)
app.synth()
