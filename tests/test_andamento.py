import json

from tjsp_cjsg.casos_de_uso.consulta.contexto import _andamento, _estruturado
from tjsp_cjsg.chat import handler
from tjsp_cjsg.helpers.seguranca import regra
from tjsp_cjsg.infra.api.agente import perguntar
from tjsp_cjsg.infra.api.andamento import registrar_etapa
from tjsp_cjsg.store import MemoryStore, get_store, set_store
from tests.apoio import criar_conta, pedir


def setup_function():
    set_store(MemoryStore())


def test_the_owner_reads_the_steps_of_the_running_query(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")

    def responder(pergunta, sessao, documento=""):
        del pergunta, sessao, documento
        registrar_etapa("Consultando o TJSP")
        return "Sem decisões."

    monkeypatch.setattr("tjsp_cjsg.chat.perguntar", responder)
    token = criar_conta("andamento@example.com")
    conversa = json.loads(pedir("POST", "/conversations", cookie=token)["body"])["id"]

    antes = pedir("GET", f"/conversations/{conversa}/andamento", cookie=token)
    assert json.loads(antes["body"]) == {"etapas": []}

    enviada = pedir(
        "POST",
        f"/conversations/{conversa}/messages",
        {"pergunta": "", "documento": "Petição sobre dano moral em contrato bancário.", "andamento": "envio-1"},
        cookie=token,
    )
    assert enviada["statusCode"] == 200

    lida = _ler(conversa, token, "envio-1")
    etapas = [etapa["texto"] for etapa in json.loads(lida["body"])["etapas"]]
    assert lida["statusCode"] == 200
    assert etapas[0] == "Pedido recebido"
    assert "Consultando o TJSP" in etapas
    assert json.loads(_ler(conversa, token, "envio-anterior")["body"]) == {"etapas": []}

    outra = criar_conta("outra@example.com")
    alheia = pedir("GET", f"/conversations/{conversa}/andamento", cookie=outra)
    assert alheia["statusCode"] == 404


def _ler(conversa: str, token: str, envio: str) -> dict:
    return handler(
        {
            "requestContext": {"http": {"method": "GET", "path": f"/conversations/{conversa}/andamento"}},
            "queryStringParameters": {"envio": envio},
            "cookies": [f"tjsp_sessao={token}"],
        },
        None,
    )


def test_reading_the_steps_has_its_own_limit():
    assert regra("GET", "/conversations/abc/andamento")[0] == "andamento"
    assert regra("GET", "/conversations/abc")[0] == "leitura"


def test_a_step_without_a_conversation_is_ignored():
    registrar_etapa("Sem conversa")
    assert get_store().get("CONV#", "ANDAMENTO") is None


def test_the_tool_result_marks_the_step_and_keeps_the_decisions_as_data(monkeypatch):
    numero = "1015366-43.2020.8.26.0008"
    payload = json.dumps(
        {
            "total": 3,
            "busca_ampla": False,
            "filtros": {"ementa": "dano moral", "tribunal": "TJSP", "pagina": 1},
            "decisoes": [
                {
                    "processo": numero,
                    "classe": "Apelação Cível",
                    "relator": "Hertha Helena de Oliveira",
                    "orgao_julgador": "2ª Câmara de Direito Privado",
                    "data_julgamento": "23/01/2024",
                    "ementa": "DANO MORAL. Negativação indevida.",
                    "link": "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=1&cdForo=0&casChecked=true",
                    "cd_acordao": "1",
                }
            ],
        },
        ensure_ascii=False,
    )

    class Client:
        def invoke_harness(self, **kwargs):
            del kwargs
            return {
                "stream": [
                    {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"toolResult": [{"text": payload}]}}},
                    {"messageStop": {"stopReason": "end_turn"}},
                ]
            }

    monkeypatch.setenv("HARNESS_ARN", "arn:test")
    token = _andamento.set("conversa-1")
    try:
        perguntar("dano moral", "s" * 33, client=Client())
    finally:
        _andamento.reset(token)

    etapas = [etapa["texto"] for etapa in get_store().get("CONV#conversa-1", "ANDAMENTO")["etapas"]]
    assert etapas == ["O agente está montando a busca", "O tribunal respondeu; montando a resposta"]
    dados = _estruturado.get()
    assert dados["tribunal"] == "TJSP"
    assert dados["total"] == 3
    assert dados["decisoes"][0]["processo"] == numero
    assert dados["decisoes"][0]["ementa"] == "DANO MORAL. Negativação indevida."
    assert "cd_acordao" not in dados["decisoes"][0]


def test_the_page_route_is_unknown_without_a_conversation(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    token = criar_conta("sem@example.com")
    resposta = handler(
        {
            "requestContext": {"http": {"method": "GET", "path": "/conversations/nao-existe/andamento"}},
            "cookies": [f"tjsp_sessao={token}"],
        },
        None,
    )
    assert resposta["statusCode"] == 404
