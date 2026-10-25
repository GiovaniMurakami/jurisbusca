"""Cada leitor fica preso a uma página salva: processo, data, relator, ementa e link."""

import json
from datetime import date
from pathlib import Path

from tjsp_cjsg.search import SearchParams, search
from tjsp_cjsg.trt import PJE, search_trt

PASTA = Path(__file__).parent / "fixtures"
HOJE = date(2026, 10, 23)


class _Estado:
    def __init__(self, body: bytes) -> None:
        self.body = body

    def exchange(self, method: str, url: str, body: bytes | None = None, headers=None):
        del method, url, body, headers
        return 200, self.body


class _Trt:
    def __init__(self, payload: dict) -> None:
        self.payload = payload

    def get_json(self, url: str):
        del url
        return 200, self.payload


def _estado(nome: str, tribunal: str) -> dict:
    bruto = (PASTA / nome).read_bytes()
    return search(
        SearchParams(ementa="dano moral", tribunal=tribunal),
        client=_Estado(bruto),
        today=HOJE,
        sleeper=lambda _seconds: None,
    )["decisoes"][0]


def test_tjba_fixture_keeps_the_decision():
    decisao = _estado("tjba.json", "TJBA")
    assert decisao["processo"] == "0500500-14.2018.8.05.0244"
    assert decisao["classe"] == "Apelacao"
    assert decisao["relator"] == "Relatora"
    assert decisao["orgao_julgador"] == "Quinta Camara Civel"
    assert decisao["data_julgamento"] == "31/01/2025"
    assert "indenizacao" in decisao["ementa"]
    assert decisao["link"].endswith("/inteiroTeor/79fba3af-58db-39d1-b184-64125b513988")


def test_tjdft_fixture_keeps_the_decision():
    decisao = _estado("tjdft.json", "TJDFT")
    assert decisao["processo"] == "0704828-95.2025.8.07.0019"
    assert decisao["relator"] == "Relator"
    assert decisao["orgao_julgador"] == "2a Turma Criminal"
    assert decisao["data_julgamento"] == "14/10/2026"
    assert "indenizacao" in decisao["ementa"]
    assert "/acordaos/2191306/inteiro-teor/" in decisao["link"]


def test_tjes_fixture_keeps_the_decision():
    decisao = _estado("tjes.json", "TJES")
    assert decisao["processo"] == "0009613-14.2020.8.08.0012"
    assert decisao["classe"] == "APELACAO CIVEL"
    assert decisao["relator"] == "Relator"
    assert decisao["orgao_julgador"] == "4a Camara Civel"
    assert decisao["data_julgamento"] == "15/05/2026"
    assert "desprovido" in decisao["ementa"]
    assert decisao["link"].endswith("/documento/1")


def test_tjpa_fixture_keeps_the_decision():
    decisao = _estado("tjpa.json", "TJPA")
    assert decisao["processo"] == "0800462-53.2022.8.14.0044"
    assert decisao["classe"] == "APELACAO CIVEL"
    assert decisao["relator"] == "Desembargadora"
    assert decisao["orgao_julgador"] == "3a Turma de Direito Publico"
    assert decisao["data_julgamento"] == "23/04/2026"
    assert "provido" in decisao["ementa"]
    assert decisao["link"].endswith("/documento/36027620")


def test_tjsc_fixture_keeps_the_decision():
    decisao = _estado("tjsc.html", "TJSC")
    assert decisao["processo"] == "5038961-92.2026.8.24.0090"
    assert decisao["classe"] == "RECURSO CIVEL"
    assert decisao["relator"] == "Relator"
    assert decisao["orgao_julgador"] == "2a Turma Recursal"
    assert decisao["data_julgamento"] == "23/01/2026"
    assert "conhecido" in decisao["ementa"]
    assert "num_processo=50389619220268240090" in decisao["link"]


def test_trt15_fixture_keeps_the_decision():
    payload = json.loads((PASTA / "trt15.json").read_text(encoding="utf-8"))
    decisao = search_trt(
        SearchParams(ementa="horas extras", tribunal="TRT15"),
        client=_Trt(payload),
        today=HOJE,
        sleeper=lambda _seconds: None,
    )["decisoes"][0]
    assert decisao["processo"] == "0010742-41.2019.5.15.0001"
    assert decisao["classe"] == "Recurso Ordinário Trabalhista"
    assert decisao["relator"] == "Nome do Relator"
    assert decisao["orgao_julgador"] == "11ª Câmara"
    assert decisao["data_julgamento"] == "08/07/2020"
    assert "adicional" in decisao["ementa"]
    assert decisao["link"] == f"{PJE}0010742-41.2019.5.15.0001"
