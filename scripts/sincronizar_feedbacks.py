"""Lê a partição FEEDBACK no DynamoDB de produção e atualiza docs/feedbacks.md sem duplicar registros."""

from __future__ import annotations

import os
from pathlib import Path

import boto3
from boto3.dynamodb.conditions import Key

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVO = RAIZ / "docs" / "feedbacks.md"
INICIO = "<!-- FEEDBACKS:INICIO -->"
FIM = "<!-- FEEDBACKS:FIM -->"
ROTULOS = {
    "tribunal": "Faltou tribunal",
    "problema": "Problema na busca",
    "duvida": "Dúvida",
    "sugestao": "Sugestão",
}


def ler_feedbacks(tabela: str, regiao: str) -> list[dict]:
    recurso = boto3.resource("dynamodb", region_name=regiao).Table(tabela)
    itens: list[dict] = []
    argumentos: dict = {"KeyConditionExpression": Key("pk").eq("FEEDBACK")}
    while True:
        resposta = recurso.query(**argumentos)
        itens.extend(resposta.get("Items") or [])
        if "LastEvaluatedKey" not in resposta:
            break
        argumentos["ExclusiveStartKey"] = resposta["LastEvaluatedKey"]
    return sorted(itens, key=lambda item: str(item.get("criadoEm") or item.get("sk") or ""), reverse=True)


def formatar(itens: list[dict]) -> str:
    if not itens:
        return "_Nenhum feedback registrado ainda._"
    linhas: list[str] = []
    for item in itens:
        data = str(item.get("criadoEm") or "")[:10] or "sem-data"
        tipo = ROTULOS.get(str(item.get("tipo") or ""), str(item.get("tipo") or "Feedback"))
        corte = f" · `{item['tribunal']}`" if item.get("tribunal") else ""
        quem = str(item.get("email") or "conta apagada")
        codigo = str(item.get("id") or str(item.get("sk") or "")[-8:])
        texto = " ".join(str(item.get("mensagem") or "").splitlines()).strip()
        linhas.append(f"- **{data}** · **{tipo}**{corte} · `{quem}` (`#{codigo}`): {texto}")
    return "\n".join(linhas)


def atualizar_arquivo(caminho: Path, bloco: str) -> None:
    atual = caminho.read_text(encoding="utf-8")
    if INICIO not in atual or FIM not in atual:
        raise RuntimeError(f"Marcadores {INICIO} / {FIM} não encontrados em {caminho}.")
    antes, resto = atual.split(INICIO, 1)
    _, depois = resto.split(FIM, 1)
    caminho.write_text(f"{antes}{INICIO}\n{bloco}\n{FIM}{depois}", encoding="utf-8")


def main() -> None:
    tabela = os.environ.get("TABELA_DYNAMO", "tjsp-jurisprudencia")
    regiao = os.environ.get("AWS_REGION", "us-east-1")
    itens = ler_feedbacks(tabela, regiao)
    atualizar_arquivo(ARQUIVO, formatar(itens))
    print(f"{len(itens)} feedback(s) sincronizados em {ARQUIVO.relative_to(RAIZ)}.")


if __name__ == "__main__":
    main()
