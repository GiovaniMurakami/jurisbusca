"""Cobre os caminhos que a suíte ainda não exercitava."""

import json
import urllib.error
import urllib.request
from datetime import date

import pytest
from botocore.exceptions import ClientError

from tjsp_cjsg.__main__ import main
from tjsp_cjsg.casos_de_uso.assinatura.plano_da_assinatura import plano_da_assinatura
from tjsp_cjsg.casos_de_uso.conta.cookie import clear_cookie, cookie_header, read_cookie
from tjsp_cjsg.casos_de_uso.conta.apoio import abrir_sessao
from tjsp_cjsg.casos_de_uso.conta.identificar_sessao import email_from_token
from tjsp_cjsg.casos_de_uso.conta.sair import logout
from tjsp_cjsg.dominio.caso_de_uso import CasoDeUso
from tjsp_cjsg.dominio.entidade.plano import PLANOS
from tjsp_cjsg.dominio.erros import SearchError
from tjsp_cjsg.infra.busca.estados import EstadoClient
from tjsp_cjsg.infra.busca.pesquisa import SearchParams
from tjsp_cjsg.infra.busca.trt import TrtClient, search_trt
from tjsp_cjsg.infra.dynamodb.repositorio import DynamoStore, get_store, set_store
from tjsp_cjsg.infra.stripe.cliente import (
    StripePagamento,
    get_pagamento,
    set_pagamento,
    verificar_assinatura,
)
from tjsp_cjsg.store import MemoryStore


class _Resposta:
    def __init__(self, body: object, status: int = 200) -> None:
        self.status = status
        self._body = body if isinstance(body, bytes) else json.dumps(body).encode()

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "_Resposta":
        return self

    def __exit__(self, *args: object) -> bool:
        return False


class _Tabela:
    def __init__(self) -> None:
        self.itens: dict[tuple[str, str], dict] = {}
        self.falha: Exception | None = None

    def put_item(self, **kwargs: object) -> None:
        if self.falha:
            raise self.falha
        item = kwargs["Item"]
        assert isinstance(item, dict)
        self.itens[(str(item["pk"]), str(item["sk"]))] = item

    def get_item(self, Key: dict) -> dict:
        item = self.itens.get((Key["pk"], Key["sk"]))
        return {"Item": item} if item else {}

    def query(self, **kwargs: object) -> dict:
        valores = kwargs["ExpressionAttributeValues"]
        assert isinstance(valores, dict)
        prefixo = valores.get(":sk")
        achados = [
            item
            for (pk, sk), item in self.itens.items()
            if pk == valores[":pk"] and (prefixo is None or sk.startswith(str(prefixo)))
        ]
        return {"Items": achados}

    def delete_item(self, Key: dict) -> None:
        self.itens.pop((Key["pk"], Key["sk"]), None)


def _loja() -> tuple[DynamoStore, _Tabela]:
    tabela = _Tabela()
    loja = DynamoStore.__new__(DynamoStore)
    loja._table = tabela
    return loja, tabela


def _abrir(monkeypatch: pytest.MonkeyPatch, respostas: list[object]) -> None:
    fila = list(respostas)

    def urlopen(request: urllib.request.Request, timeout: int = 20) -> _Resposta:
        del request, timeout
        item = fila.pop(0)
        if isinstance(item, Exception):
            raise item
        assert isinstance(item, _Resposta)
        return item

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)


def test_main_prints_the_result_and_the_court_error(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr("tjsp_cjsg.__main__.search", lambda params: {"total": 1, "ementa": params.ementa})
    assert main(["--ementa", "dano moral", "--pagina", "1"]) == 0
    assert "dano moral" in capsys.readouterr().out

    def falha(params: SearchParams) -> dict:
        del params
        raise SearchError("O e-SAJ não respondeu.")

    monkeypatch.setattr("tjsp_cjsg.__main__.search", falha)
    assert main(["--livre", "dano moral"]) == 1
    assert "não respondeu" in capsys.readouterr().err


def test_a_use_case_is_executed_by_the_route() -> None:
    assert CasoDeUso.executar(object()) is None
    import tjsp_cjsg.estados as estados
    import tjsp_cjsg.tribunais as tribunais

    assert estados.search_estado is not None
    assert "TJSP" in tribunais.tribunais_aceitos()


def test_the_session_cookie_round_trip() -> None:
    seguro = cookie_header("abc", secure=True)
    assert "Secure" in seguro
    assert "Secure" in clear_cookie(secure=True)
    assert "Max-Age=0" in clear_cookie(secure=False)
    evento = {"headers": {}, "cookies": ["outra=1", "tjsp_sessao=token-da-sessao"]}
    assert read_cookie(evento) == "token-da-sessao"
    assert read_cookie({"headers": {}}) == ""


def test_memory_store_refuses_a_duplicate() -> None:
    loja = MemoryStore()
    assert loja.put({"pk": "a", "sk": "b", "n": 1}) is True
    assert loja.put({"pk": "a", "sk": "b", "n": 2}, if_absent=True) is False
    assert loja.get("a", "b")["n"] == 1


def test_logout_removes_the_session() -> None:
    loja = MemoryStore()
    logout("", loja)
    logout("abc", loja)
    token = abrir_sessao(loja, "ana@example.com")
    assert any(sk.startswith("SESSION#") for (_pk, sk) in loja.rows)
    logout(token, loja)
    assert loja.rows == {}


def test_a_session_without_a_profile_does_not_open() -> None:
    loja = MemoryStore()
    token = abrir_sessao(loja, "ana@example.com")

    assert email_from_token(token, loja) is None
    loja.put({"pk": "USER#ana@example.com", "sk": "PROFILE", "email": "ana@example.com"})
    assert email_from_token(token, loja) == "ana@example.com"


def test_dynamo_store_reads_and_writes_without_calling_aws() -> None:
    loja, tabela = _loja()
    assert loja.put({"pk": "USER#a", "sk": "PROFILE", "email": "a"}) is True
    assert loja.get("USER#a", "PROFILE")["email"] == "a"
    assert loja.get("USER#a", "AUSENTE") is None
    assert loja.query_pk("USER#a")[0]["sk"] == "PROFILE"
    assert loja.query_pk("USER#a", "PROF")[0]["email"] == "a"
    loja.delete("USER#a", "PROFILE")
    assert tabela.itens == {}

    tabela.falha = ClientError(
        {"Error": {"Code": "ConditionalCheckFailedException", "Message": "existe"}},
        "PutItem",
    )
    assert loja.put({"pk": "USER#a", "sk": "PROFILE"}, if_absent=True) is False
    tabela.falha = ClientError({"Error": {"Code": "ThrottlingException", "Message": "lento"}}, "PutItem")
    with pytest.raises(ClientError):
        loja.put({"pk": "USER#a", "sk": "PROFILE"})


def test_get_store_uses_the_table_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TABLE_NAME", "tjsp-jurisprudencia")
    criado: dict[str, str] = {}

    class Recurso:
        def Table(self, nome: str) -> object:
            criado["nome"] = nome
            return object()

    monkeypatch.setattr("boto3.resource", lambda servico: Recurso())
    set_store(None)
    try:
        loja = get_store()
        assert criado["nome"] == "tjsp-jurisprudencia"
        assert get_store() is loja
    finally:
        set_store(None)


def test_plano_da_assinatura_reads_metadata_and_the_price(monkeypatch: pytest.MonkeyPatch) -> None:
    assert plano_da_assinatura({"metadata": {"plano": "teste"}}) == "teste"
    assert plano_da_assinatura({"metadata": {"plano": "bypass"}}) is None
    assert plano_da_assinatura({"items": {"data": ["ruim", {"price": {"lookup_key": "jurisbusca_teste"}}]}}) == "teste"
    assert plano_da_assinatura({"items": {"data": [{"price": {"lookup_key": "assessor_teste"}}]}}) == "teste"
    monkeypatch.setenv("STRIPE_PRICE_TESTE", "price_teste")
    assert plano_da_assinatura({"items": {"data": [{"price": {"id": "price_teste"}}]}}) == "teste"
    assert plano_da_assinatura({"items": {"data": [{"price": {"id": "price_outro"}}]}}) is None
    assert plano_da_assinatura({}) is None


def test_stripe_customer_delete_treats_a_missing_customer_as_done(monkeypatch: pytest.MonkeyPatch) -> None:
    import io

    monkeypatch.setenv("STRIPE_SECRET_KEY", "sk_test")
    StripePagamento().encerrar("")
    _abrir(monkeypatch, [_Resposta({"id": "cus_1", "deleted": True})])
    StripePagamento().encerrar("cus_1")
    _abrir(
        monkeypatch,
        [
            urllib.error.HTTPError(
                "https://api.stripe.com/v1/customers/cus_1",
                404,
                "missing",
                hdrs=None,
                fp=io.BytesIO(b"{}"),
            )
        ],
    )
    StripePagamento().encerrar("cus_1")
    _abrir(
        monkeypatch,
        [
            urllib.error.HTTPError(
                "https://api.stripe.com/v1/customers/cus_1",
                500,
                "erro",
                hdrs=None,
                fp=io.BytesIO(b"{}"),
            )
        ],
    )
    with pytest.raises(ValueError, match="falar com o Stripe"):
        StripePagamento().encerrar("cus_1")


def test_stripe_checkout_and_lookup(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("STRIPE_SECRET_KEY", "sk_test")
    monkeypatch.setenv("STRIPE_PRICE_TESTE", "price_teste")
    _abrir(monkeypatch, [_Resposta({"url": "https://checkout.stripe.test/sessao"})])
    assert StripePagamento().checkout(
        email="ana@example.com",
        plano=PLANOS["teste"],
        retorno="https://jurisbusca.test",
        customer_id="cus_1",
    ) == "https://checkout.stripe.test/sessao"

    monkeypatch.delenv("STRIPE_PRICE_TESTE", raising=False)
    _abrir(
        monkeypatch,
        [
            _Resposta({"data": [{"id": "price_lookup"}]}),
            _Resposta({"url": "https://checkout.stripe.test/sem-cliente"}),
        ],
    )
    assert "sem-cliente" in StripePagamento().checkout(
        email="ana@example.com",
        plano=PLANOS["teste"],
        retorno="https://jurisbusca.test",
        customer_id="",
    )

    _abrir(monkeypatch, [_Resposta({"data": []}), _Resposta({"data": []})])
    with pytest.raises(ValueError, match="publicado"):
        StripePagamento().checkout(
            email="ana@example.com",
            plano=PLANOS["teste"],
            retorno="https://jurisbusca.test",
            customer_id="",
        )

    monkeypatch.setenv("STRIPE_PRICE_TESTE", "price_teste")
    _abrir(monkeypatch, [_Resposta({})])
    with pytest.raises(ValueError, match="endereço"):
        StripePagamento().checkout(
            email="ana@example.com",
            plano=PLANOS["teste"],
            retorno="https://jurisbusca.test",
            customer_id="cus_1",
        )


def test_stripe_signature_and_subscription_lookup(monkeypatch: pytest.MonkeyPatch) -> None:
    corpo = b'{"id":"evt_1","type":"customer.subscription.updated"}'
    with pytest.raises(ValueError, match="configurado"):
        verificar_assinatura(corpo, "", "")
    with pytest.raises(ValueError, match="não confere"):
        verificar_assinatura(corpo, "t=abc", "segredo", agora=1)
    with pytest.raises(ValueError, match="expirou"):
        verificar_assinatura(corpo, "t=1,v1=abc", "segredo", agora=10_000)
    with pytest.raises(ValueError, match="não confere"):
        verificar_assinatura(corpo, "t=100,v1=assinatura-errada", "segredo", agora=100)
    with pytest.raises(ValueError, match="JSON"):
        import hashlib
        import hmac

        carimbo = "100"
        esperado = hmac.new(b"segredo", f"{carimbo}.".encode() + b"[", hashlib.sha256).hexdigest()
        verificar_assinatura(b"[", f"t={carimbo},v1={esperado}", "segredo", agora=100)

    monkeypatch.setenv("STRIPE_SECRET_KEY", "sk_test")
    _abrir(monkeypatch, [_Resposta([])])
    with pytest.raises(ValueError, match="falar com o Stripe"):
        StripePagamento().assinatura("sub_1")
    monkeypatch.delenv("STRIPE_SECRET_KEY", raising=False)
    with pytest.raises(ValueError, match="configurado"):
        StripePagamento().assinatura("sub_1")

    monkeypatch.setenv("STRIPE_SECRET_KEY", "sk_test")
    _abrir(
        monkeypatch,
        [
            _Resposta({"data": [{"id": "cus_1"}]}),
            _Resposta({"data": [{"metadata": {"plano": "teste"}, "id": "sub_1"}]}),
        ],
    )
    achada = StripePagamento().buscar("ana@example.com")
    assert achada is not None
    assert achada["metadata"]["plano"] == "teste"
    assert achada["customer"] == "cus_1"

    _abrir(monkeypatch, [_Resposta({"data": []})])
    assert StripePagamento().buscar("ninguem@example.com") is None

    _abrir(monkeypatch, [_Resposta({"id": "sub_1", "cancel_at_period_end": False})])
    renovada = StripePagamento().definir_renovacao("sub_1", True)
    assert renovada["cancel_at_period_end"] is False

    erro = urllib.error.HTTPError("https://api.stripe.com", 402, "pagamento", hdrs=None, fp=None)
    _abrir(monkeypatch, [erro])
    with pytest.raises(ValueError, match="falar com o Stripe"):
        StripePagamento().definir_renovacao("sub_1", False)

    set_pagamento(None)
    assert isinstance(get_pagamento(), StripePagamento)
    set_pagamento(None)

    import hashlib
    import hmac

    lista = b"[]"
    carimbo = "100"
    assinatura = hmac.new(b"segredo", f"{carimbo}.".encode() + lista, hashlib.sha256).hexdigest()
    with pytest.raises(ValueError, match="JSON"):
        verificar_assinatura(lista, f"t={carimbo},v1={assinatura}", "segredo", agora=100)

    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "segredo")
    import time

    agora = str(int(time.time()))
    valido = hmac.new(b"segredo", f"{agora}.".encode() + corpo, hashlib.sha256).hexdigest()
    evento = StripePagamento().evento(corpo, f"t={agora},v1={valido}")
    assert evento["id"] == "evt_1"

    _abrir(monkeypatch, [_Resposta({"data": [{"id": ""}]})])
    assert StripePagamento().buscar("ana@example.com") is None
    _abrir(
        monkeypatch,
        [
            _Resposta({"data": [{"id": "cus_1"}]}),
            _Resposta({"data": ["ruim", {"metadata": {}, "id": "sub_sem_plano"}]}),
            _Resposta({"data": []}),
        ],
    )
    assert StripePagamento().buscar("ana@example.com") is None


def test_trt_client_reads_json_and_an_http_error() -> None:
    import io

    class Ok:
        def open(self, request: object, timeout: int = 20) -> _Resposta:
            del request, timeout
            return _Resposta({"ok": True})

    cliente = TrtClient()
    cliente._opener = Ok()
    assert cliente.get_json("https://jurisprudencia.jt.jus.br/exemplo") == (200, {"ok": True})

    class Http:
        def open(self, request: object, timeout: int = 20) -> object:
            del request, timeout
            raise urllib.error.HTTPError(
                "https://jurisprudencia.jt.jus.br/exemplo",
                429,
                "limite",
                hdrs=None,
                fp=io.BytesIO(b'{"erro": 1}'),
            )

    cliente._opener = Http()
    assert cliente.get_json("https://jurisprudencia.jt.jus.br/exemplo") == (429, {"erro": 1})


def test_trt_and_state_clients_report_a_dropped_connection() -> None:
    class Travado:
        def open(self, request: object, timeout: int = 20) -> object:
            del request, timeout
            raise urllib.error.URLError("timed out")

    trt = TrtClient()
    trt._opener = Travado()
    with pytest.raises(SearchError, match="TRT-15 não respondeu"):
        trt.get_json("https://jurisprudencia.jt.jus.br/exemplo")

    estado = EstadoClient()
    estado._opener = Travado()
    with pytest.raises(SearchError, match="tribunal não respondeu"):
        estado.exchange("GET", "https://exemplo.test")


def test_trt_refuses_a_bad_payload() -> None:
    class Cliente:
        def __init__(self, status: int, body: object) -> None:
            self.status = status
            self.body = body

        def get_json(self, url: str) -> tuple[int, object]:
            del url
            return self.status, self.body

    hoje = date(2026, 10, 24)
    params = SearchParams(ementa="horas extras", tribunal="TRT15")
    with pytest.raises(SearchError, match="limitou"):
        search_trt(params, client=Cliente(429, {}), today=hoje, sleeper=lambda _seconds: None)
    with pytest.raises(SearchError, match="recusou"):
        search_trt(params, client=Cliente(403, {}), today=hoje, sleeper=lambda _seconds: None)
    with pytest.raises(SearchError, match="não devolveu a consulta"):
        search_trt(params, client=Cliente(200, []), today=hoje, sleeper=lambda _seconds: None)
    with pytest.raises(SearchError, match="total"):
        search_trt(params, client=Cliente(200, {"quantidadeTotal": "muitos"}), today=hoje, sleeper=lambda _seconds: None)

    payload = search_trt(
        SearchParams(livre="horas", aspas=True, tribunal="TRT15", tipo="D"),
        client=Cliente(
            200,
            {
                "quantidadeTotal": 1,
                "documentos": [
                    {
                        "numeroProcesso": "0010742-41.2019.5.15.0001",
                        "conteudoDocumento": "<p>" + ("horas " * 800) + "</p>",
                        "orgaoJulgador": "Gabinete",
                        "nomeRedator": "Relatora",
                    },
                    "ignorado",
                ],
            },
        ),
        today=hoje,
        sleeper=lambda _seconds: None,
    )
    assert payload["decisoes"][0]["ementa_truncada"] is True
    assert payload["decisoes"][0]["orgao_julgador"] == "Gabinete"
