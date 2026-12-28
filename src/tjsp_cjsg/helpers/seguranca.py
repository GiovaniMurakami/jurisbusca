"""Cabeçalhos, origem, tamanho e teto de tentativas da função de chat.

O desenho segue o da API do campeonato: Helmet em toda resposta, origem
numa lista fechada, corpo de até 100 KB, texto sem marcação e contagem
por 15 minutos.
"""

from __future__ import annotations

import re
import time

from tjsp_cjsg.dominio.gateway.repositorio import Store


def _tabela(store: Store | None) -> Store:
    if store is not None:
        return store
    from tjsp_cjsg.composicao.repositorios import obter

    return obter()

ORIGENS = frozenset(
    {
        "https://jurisbusca.com.br",
        "https://www.jurisbusca.com.br",
        "https://homolog.jurisbusca.com.br",
        "https://main.d34vbamn1fgnay.amplifyapp.com",
        "https://homolog.d34vbamn1fgnay.amplifyapp.com",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
        "http://127.0.0.1:5175",
        "http://localhost:5173",
    }
)

MAX_CORPO = 100_000
JANELA = 15 * 60
LIMITES = {
    "auth": 60,
    "conta": 18,
    "leitura": 120,
    # A página lê o andamento a cada segundo e meio enquanto a consulta roda.
    "andamento": 900,
    "mutacao": 72,
    "consulta": 48,
    # Pela borda do CloudFront muita gente divide o mesmo IP; o evento do site é só um contador.
    "evento": 600,
    # A 1ª busca sem login: rajada curta por IP, além do teto de 1 busca real no caso de uso.
    "anonima": 20,
}
MSG_TENTATIVAS = "Muitas tentativas. Tente novamente em 15 minutos."
MSG_REQUISICOES = "Muitas requisições. Tente novamente em 15 minutos."
MSG_CONSULTAS = "Muitas consultas. Tente novamente em 15 minutos."
MSG_ANONIMA = "Muitas buscas anônimas. Tente novamente em 15 minutos."

_CABECALHOS = {
    "content-security-policy": (
        "default-src 'self';base-uri 'self';font-src 'self' https: data:;form-action 'self';"
        "frame-ancestors 'self';img-src 'self' data:;object-src 'none';script-src 'self';"
        "script-src-attr 'none';style-src 'self' https: 'unsafe-inline';upgrade-insecure-requests"
    ),
    "cross-origin-opener-policy": "same-origin",
    "cross-origin-resource-policy": "cross-origin",
    "origin-agent-cluster": "?1",
    "referrer-policy": "no-referrer",
    "strict-transport-security": "max-age=31536000; includeSubDomains",
    "x-content-type-options": "nosniff",
    "x-dns-prefetch-control": "off",
    "x-download-options": "noopen",
    "x-frame-options": "SAMEORIGIN",
    "x-permitted-cross-domain-policies": "none",
    "x-xss-protection": "0",
}
_MARCACAO = re.compile(r"<[^>]*>")


class LimiteExcedido(Exception):
    def __init__(self, message: str, cabecalhos: dict[str, str]) -> None:
        super().__init__(message)
        self.cabecalhos = cabecalhos


def cabecalhos() -> dict[str, str]:
    return dict(_CABECALHOS)


def origem_permitida(origem: str) -> bool:
    if not origem:
        return True
    return origem.strip().rstrip("/") in ORIGENS


def sanitizar(valor: object) -> object:
    if isinstance(valor, str):
        return _MARCACAO.sub("", valor).replace("\0", "")
    if isinstance(valor, list):
        return [sanitizar(item) for item in valor]
    if isinstance(valor, dict):
        return {chave: sanitizar(item) for chave, item in valor.items()}
    return valor


def regra(method: str, path: str) -> tuple[str, str] | None:
    if method == "POST" and path in {"/signup", "/login", "/confirmar", "/email/reenviar", "/senha/esqueci", "/senha/redefinir", "/oauth/authorize", "/oauth/token", "/oauth/register"}:
        return "auth", MSG_TENTATIVAS
    if method == "POST" and path == "/logout":
        return "conta", MSG_TENTATIVAS
    if method == "POST" and path == "/eventos":
        return "evento", MSG_REQUISICOES
    if method == "POST" and path == "/busca-anonima":
        return "anonima", MSG_ANONIMA
    if method == "POST" and (path in {"", "/", "/mcp"} or path.endswith("/messages")):
        return "consulta", MSG_CONSULTAS
    if method in {"POST", "DELETE"}:
        return "mutacao", MSG_TENTATIVAS
    if method == "GET" and path.startswith("/conversations/") and path.endswith("/andamento"):
        return "andamento", MSG_REQUISICOES
    if method == "GET":
        return "leitura", MSG_REQUISICOES
    return None


def identidades(event: dict, body: dict, email: str | None) -> list[str]:
    if email:
        return [email.strip().lower()]
    informado = str(body.get("email") or "").strip().lower()
    ip = _ip(event)
    if informado:
        return [informado, ip]
    return [ip]


def reservar(bucket: str, chaves: list[str], *, store: Store | None = None) -> dict[str, str]:
    limite = LIMITES[bucket]
    tabela = _tabela(store)
    agora = int(time.time())
    anotado: dict[str, str] | None = None
    for chave in chaves:
        cabecalhos_da_chave, estourou = _contar(tabela, bucket, chave, limite, agora)
        if anotado is None or int(cabecalhos_da_chave["ratelimit-remaining"]) < int(anotado["ratelimit-remaining"]):
            anotado = cabecalhos_da_chave
        if estourou:
            raise LimiteExcedido(_mensagem(bucket), cabecalhos_da_chave)
    return anotado or {}


def _mensagem(bucket: str) -> str:
    if bucket == "consulta":
        return MSG_CONSULTAS
    if bucket == "anonima":
        return MSG_ANONIMA
    if bucket in {"leitura", "andamento", "evento"}:
        return MSG_REQUISICOES
    return MSG_TENTATIVAS


def _contar(tabela: Store, bucket: str, chave: str, limite: int, agora: int) -> tuple[dict[str, str], bool]:
    pk = f"RATE#{bucket}"
    item = tabela.get(pk, chave)
    if item is None or int(item.get("expira") or 0) <= agora:
        expira = agora + JANELA
        hits = 1
        tabela.put({"pk": pk, "sk": chave, "hits": hits, "expira": expira, "ttl": expira})
    else:
        expira = int(item["expira"])
        hits = int(item.get("hits") or 0) + 1
        item["hits"] = hits
        tabela.put(item)
    restante = max(limite - hits, 0)
    cabecalhos_da_chave = {
        "ratelimit-limit": str(limite),
        "ratelimit-remaining": str(restante),
        "ratelimit-reset": str(max(expira - agora, 0)),
    }
    return cabecalhos_da_chave, hits > limite


def _ip(event: dict) -> str:
    http = event.get("requestContext", {}).get("http", {})
    ip = str(http.get("sourceIp") or "").strip()
    return ip or "desconhecido"
