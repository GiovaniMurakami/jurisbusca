"""Diagnostica o "O e-SAJ não respondeu".

  python scripts/diagnosticar_esaj.py falhas [--estagio production|homolog] [--horas 24]
      Agrupa as linhas `falha_de_rede` das duas funções (chat e busca) por causa, host e função,
      e lista a pausa de cada corte. É o que mostra se a recusa vem de uma função só.

  python scripts/diagnosticar_esaj.py sonda [--base https://esaj.tjsp.jus.br/cjsg] [--vezes 5]
      Mede, desta máquina, o DNS, a conexão TCP, o TLS e a primeira resposta do e-SAJ,
      sem enviar texto de busca.

Usa as credenciais AWS do profile padrão. Nada aqui grava na tabela.
"""

from __future__ import annotations

import argparse
import collections
import json
import socket
import ssl
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

REGIAO = "us-east-1"
GRUPOS = {
    "production": {
        "chat": "TjspJurisprudencia-ChatLogs086E826C-kET3nQLaovGJ",
        "busca": "TjspJurisprudencia-SearchLogsF6BCD1F4-WO5WeAK0DpOP",
        "tabela": "tjsp-jurisprudencia",
    },
    "homolog": {
        "chat": "TjspJurisprudenciaHomolog-ChatLogs086E826C-0okT7hUR7GIO",
        "busca": "TjspJurisprudenciaHomolog-SearchLogsF6BCD1F4-LlJLj8bbspLk",
        "tabela": "tjsp-jurisprudencia-homolog",
    },
}


def falhas(estagio: str, horas: int) -> None:
    import boto3

    grupos = GRUPOS[estagio]
    logs = boto3.client("logs", region_name=REGIAO)
    inicio = int((datetime.now(timezone.utc) - timedelta(hours=horas)).timestamp() * 1000)
    contagem: collections.Counter = collections.Counter()
    ultimas: dict[tuple, dict] = {}
    consultas: collections.Counter = collections.Counter()
    for funcao in ("chat", "busca"):
        paginas = logs.get_paginator("filter_log_events").paginate(
            logGroupName=grupos[funcao], startTime=inicio, filterPattern='?"Consultas" ?"falha_de_rede"'
        )
        for pagina in paginas:
            for evento in pagina["events"]:
                try:
                    linha = json.loads(evento["message"])
                except ValueError:
                    continue
                if linha.get("evento") == "falha_de_rede":
                    chave = (funcao, linha["host"], linha["causa"], linha.get("errno"))
                    contagem[chave] += 1
                    ultimas[chave] = {**linha, "quando": evento["timestamp"]}
                elif "Consultas" in linha:
                    consultas[(funcao, linha["tribunal"], linha["tipo"])] += 1
    print(f"== Consultas nas últimas {horas} h ({estagio})")
    for (funcao, tribunal, tipo), total in sorted(consultas.items()):
        print(f"  {funcao:5} {tribunal:6} {tipo:14} {total}")
    print(f"== Falhas de conexão com o tribunal nas últimas {horas} h")
    if not contagem:
        print("  nenhuma linha falha_de_rede (a versão com o registro pode não estar no ar ainda)")
    for chave, total in contagem.most_common():
        funcao, host, causa, numero = chave
        exemplo = ultimas[chave]
        quando = datetime.fromtimestamp(exemplo["quando"] / 1000, timezone.utc).strftime("%d/%m %H:%M:%S UTC")
        print(f"  {total:4}x  função={funcao} host={host} causa={causa} errno={numero} ~{exemplo['ms']} ms")
        print(f"        última {quando}: {exemplo['erro']}")
    print("== Pausas ativas")
    tabela = boto3.resource("dynamodb", region_name=REGIAO).Table(grupos["tabela"])
    itens = tabela.scan(
        FilterExpression="begins_with(pk, :p)", ExpressionAttributeValues={":p": "PAUSA#"}
    ).get("Items", [])
    agora = time.time()
    ativas = [item for item in itens if float(item.get("ttl") or 0) > agora]
    for item in ativas:
        print(f"  {item['tribunal']} {item['tipo']} por mais {int(float(item['ttl']) - agora)} s")
    if not ativas:
        print("  nenhuma")


def sonda(base: str, vezes: int) -> None:
    partes = urllib.parse.urlsplit(base)
    host = partes.hostname or ""
    for numero in range(1, vezes + 1):
        etapas: list[str] = []
        try:
            t0 = time.monotonic()
            enderecos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
            t1 = time.monotonic()
            etapas.append(f"dns {int((t1 - t0) * 1000)} ms ({len({e[4][0] for e in enderecos})} IPs)")
            conexao = socket.create_connection(enderecos[0][4][:2], timeout=8)
            t2 = time.monotonic()
            etapas.append(f"tcp {int((t2 - t1) * 1000)} ms")
            seguro = ssl.create_default_context().wrap_socket(conexao, server_hostname=host)
            t3 = time.monotonic()
            etapas.append(f"tls {int((t3 - t2) * 1000)} ms")
            seguro.close()
            pedido = urllib.request.Request(
                f"{base}/consultaCompleta.do", headers={"User-Agent": "tjsp-jurisprudencia-diagnostico"}
            )
            with urllib.request.urlopen(pedido, timeout=8) as resposta:
                resposta.read(2048)
                etapas.append(f"GET {resposta.status} em {int((time.monotonic() - t3) * 1000)} ms")
        except Exception as exc:  # o ponto é mostrar o que quebrou
            motivo = getattr(exc, "reason", exc)
            etapas.append(f"FALHOU: {type(motivo).__name__}: {motivo}")
        print(f"[{numero}] " + " | ".join(etapas))
        time.sleep(1)


def main() -> None:
    analisador = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = analisador.add_subparsers(dest="comando", required=True)
    f = sub.add_parser("falhas")
    f.add_argument("--estagio", choices=sorted(GRUPOS), default="production")
    f.add_argument("--horas", type=int, default=24)
    s = sub.add_parser("sonda")
    s.add_argument("--base", default="https://esaj.tjsp.jus.br/cjsg")
    s.add_argument("--vezes", type=int, default=5)
    args = analisador.parse_args()
    if args.comando == "falhas":
        falhas(args.estagio, args.horas)
    else:
        sonda(args.base, args.vezes)


if __name__ == "__main__":
    main()
