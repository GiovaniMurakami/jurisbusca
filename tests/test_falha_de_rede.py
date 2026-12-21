import json
import urllib.error

import pytest

from tjsp_cjsg.dominio.erros import SearchError
from tjsp_cjsg.infra.busca.pesquisa import EsajClient


class _Recusa:
    def __init__(self, erro: Exception) -> None:
        self.erro = erro

    def open(self, request, timeout=None):
        raise self.erro


def _linha(capsys) -> dict:
    saidas = [linha for linha in capsys.readouterr().out.splitlines() if "falha_de_rede" in linha]
    assert len(saidas) == 1
    return json.loads(saidas[0])


def test_a_connection_failure_logs_the_real_cause_without_the_search_text(capsys):
    cliente = EsajClient(user_agent="teste")
    cliente._opener = _Recusa(urllib.error.URLError(ConnectionResetError(104, "Connection reset by peer")))

    with pytest.raises(SearchError, match="não respondeu"):
        cliente.post_form("https://esaj.tjsp.jus.br/cjsg/resultadoCompleta.do?x=1", [("dados.buscaEmenta", "dano moral")])

    linha = _linha(capsys)
    assert linha["evento"] == "falha_de_rede"
    assert linha["host"] == "esaj.tjsp.jus.br"
    assert linha["caminho"] == "/cjsg/resultadoCompleta.do"
    assert linha["metodo"] == "POST"
    assert linha["causa"] == "ConnectionResetError"
    assert linha["errno"] == 104
    assert "dano moral" not in json.dumps(linha)
    assert "x=1" not in json.dumps(linha)
    assert linha["_aws"]["CloudWatchMetrics"][0]["Metrics"][0]["Name"] == "FalhasDeRede"


def test_an_http_refusal_is_logged_with_its_own_class(capsys):
    cliente = EsajClient(user_agent="teste")
    erro = urllib.error.HTTPError("https://esaj.tjsp.jus.br/x", 403, "Forbidden", {}, None)
    cliente._opener = _Recusa(erro)

    with pytest.raises(SearchError, match="recusou"):
        cliente.get("https://esaj.tjsp.jus.br/cjsg/consultaCompleta.do")

    assert _linha(capsys)["causa"] == "HTTPError"
