"""Envio pela SES e a caixa em memória dos testes."""

from __future__ import annotations

import os

from tjsp_cjsg.dominio.erros import AuthError
from tjsp_cjsg.dominio.gateway.correio import Correio


class Memoria:
    def __init__(self) -> None:
        self.mensagens: list[tuple[str, str, str, str]] = []

    def enviar(self, destino: str, assunto: str, texto: str, html: str = "") -> None:
        self.mensagens.append((destino, assunto, texto, html))

    def limpar(self) -> None:
        self.mensagens.clear()

    def ultimo_token(self) -> str:
        if not self.mensagens:
            raise AssertionError("nenhum e-mail")
        texto = self.mensagens[-1][2]
        inicio = texto.find("token=")
        if inicio < 0:
            raise AssertionError("o e-mail não tem token")
        return texto[inicio + len("token=") :].split()[0].strip()


class SesCorreio:
    def __init__(self, client=None, origem: str | None = None) -> None:
        self.origem = origem or os.environ.get("SES_FROM", "")
        self._client = client

    def enviar(self, destino: str, assunto: str, texto: str, html: str = "") -> None:
        if not self.origem:
            raise AuthError("Não foi possível enviar o e-mail.", 502)
        client = self._client
        if client is None:
            import boto3

            client = boto3.client("sesv2", region_name=os.environ.get("AWS_REGION", "us-east-1"))
        corpo: dict[str, dict[str, str]] = {"Text": {"Data": texto, "Charset": "UTF-8"}}
        if html:
            corpo["Html"] = {"Data": html, "Charset": "UTF-8"}
        try:
            client.send_email(
                FromEmailAddress=self.origem,
                Destination={"ToAddresses": [destino]},
                Content={
                    "Simple": {
                        "Subject": {"Data": assunto, "Charset": "UTF-8"},
                        "Body": corpo,
                    }
                },
            )
        except AuthError:
            raise
        except Exception as exc:
            raise AuthError("Não foi possível enviar o e-mail.", 502) from exc


_memoria: Memoria | None = None
_definido: Correio | None = None


def memoria() -> Memoria:
    global _memoria
    if _memoria is None:
        _memoria = Memoria()
    return _memoria


def definir(correio: Correio | None) -> None:
    global _definido
    _definido = correio


def obter() -> Correio:
    if _definido is not None:
        return _definido
    if os.environ.get("SES_FROM"):
        return SesCorreio()
    return memoria()
