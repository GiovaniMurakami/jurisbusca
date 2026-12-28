"""A busca sem login: até 10 pesquisas reais por dia e o bloqueio da 11ª."""

import hashlib
import json
import time

from tjsp_cjsg.store import MemoryStore, get_store, set_store

from tests.apoio import pedir


def setup_function():
    set_store(MemoryStore())


def _busca(params, **_kwargs):
    return {
        "total": 2,
        "busca_ampla": False,
        "filtros": {"ementa": params.ementa, "tribunal": params.tribunal},
        "decisoes": [
            {
                "processo": "1016147-06.2025.8.26.0068",
                "classe": "Apelação Cível",
                "relator": "Luis Carlos de Barros",
                "orgao_julgador": "20ª Câmara de Direito Privado",
                "data_julgamento": "17/11/2026",
                "ementa": "ATRASO DE VOO. Dano moral. Indenização devida.",
                "link": "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=1&cdForo=0&casChecked=true",
            }
        ],
    }


def _chave(sessao: str, ip: str = "desconhecido") -> str:
    return hashlib.sha256(f"{ip}|{sessao}".encode()).hexdigest()[:40]


def test_dez_buscas_anonimas_no_dia_e_a_decima_primeira_e_bloqueada(monkeypatch):
    monkeypatch.setattr("tjsp_cjsg.casos_de_uso.consulta.busca_anonima.search", _busca)
    sessao = "sessao-anonima-teste-01"
    primeira = None
    for indice in range(10):
        resposta = pedir(
            "POST",
            "/busca-anonima",
            {"pergunta": "TJSP — Dano moral atraso de voo", "sessao": sessao},
        )
        assert resposta["statusCode"] == 200
        corpo = json.loads(resposta["body"])
        assert corpo["consumiu"] is True
        assert corpo["usadas"] == indice + 1
        assert corpo["restantes"] == 9 - indice
        assert corpo["limite"] == 10
        if indice == 0:
            primeira = corpo
    bloqueada = pedir(
        "POST",
        "/busca-anonima",
        {"pergunta": "TJSP — Negativação indevida", "sessao": sessao},
    )

    assert primeira is not None
    assert primeira["tribunal"] == "TJSP"
    assert primeira["decisoes"][0]["processo"] == "1016147-06.2025.8.26.0068"
    assert "ATRASO DE VOO" in primeira["decisoes"][0]["ementa"]
    assert bloqueada["statusCode"] == 402
    erro = json.loads(bloqueada["body"])["erro"].lower()
    assert "10 pesquisas" in erro or "90%" in erro


def test_outra_sessao_ainda_pesquisa_no_mesmo_dia(monkeypatch):
    monkeypatch.setattr("tjsp_cjsg.casos_de_uso.consulta.busca_anonima.search", _busca)
    for _ in range(10):
        pedir("POST", "/busca-anonima", {"pergunta": "dano moral atraso de voo", "sessao": "sessao-a"})
    outra = pedir("POST", "/busca-anonima", {"pergunta": "negativacao indevida", "sessao": "sessao-b"})
    assert outra["statusCode"] == 200
    assert json.loads(outra["body"])["restantes"] == 9


def test_refinamento_anonimo_nao_consome_a_busca(monkeypatch):
    chamadas = []

    def busca(params, **_kwargs):
        chamadas.append(params)
        return _busca(params)

    monkeypatch.setattr("tjsp_cjsg.casos_de_uso.consulta.busca_anonima.search", busca)
    vago = pedir("POST", "/busca-anonima", {"pergunta": "???", "sessao": "sessao-refino-01"})
    real = pedir(
        "POST",
        "/busca-anonima",
        {"pergunta": "TRT-2 — Horas extras cargo de confiança", "sessao": "sessao-refino-01"},
    )

    assert vago["statusCode"] == 200
    corpo_vago = json.loads(vago["body"])
    assert corpo_vago["consumiu"] is False
    assert corpo_vago["precisaRefinar"] is True
    assert corpo_vago["restantes"] == 10
    assert "não consumiu" in corpo_vago["texto"]
    assert real["statusCode"] == 200
    corpo_real = json.loads(real["body"])
    assert corpo_real["consumiu"] is True
    assert corpo_real["tribunal"] == "TRT2"
    assert corpo_real["restantes"] == 9
    assert len(chamadas) == 1


def test_cota_antiga_de_uma_busca_ainda_libera_as_outras_nove(monkeypatch):
    monkeypatch.setattr("tjsp_cjsg.casos_de_uso.consulta.busca_anonima.search", _busca)
    sessao = "sessao-legada-01"
    agora = int(time.time())
    get_store().put(
        {
            "pk": f"ANON#{_chave(sessao)}",
            "sk": "BUSCA",
            "expira": agora + 3600,
            "ttl": agora + 3600,
            "em": agora,
        }
    )
    segunda = pedir("POST", "/busca-anonima", {"pergunta": "dano moral atraso de voo", "sessao": sessao})
    corpo = json.loads(segunda["body"])
    assert segunda["statusCode"] == 200
    assert corpo["usadas"] == 2
    assert corpo["restantes"] == 8
