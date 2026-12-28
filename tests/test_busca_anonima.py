"""A 1ª busca sem login e o bloqueio da 2ª busca real."""

import json

from tjsp_cjsg.store import MemoryStore, set_store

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


def test_primeira_busca_anonima_funciona_e_segunda_e_bloqueada(monkeypatch):
    monkeypatch.setattr("tjsp_cjsg.casos_de_uso.consulta.busca_anonima.search", _busca)
    primeira = pedir(
        "POST",
        "/busca-anonima",
        {"pergunta": "TJSP — Dano moral atraso de voo", "sessao": "sessao-anonima-teste-01"},
    )
    segunda = pedir(
        "POST",
        "/busca-anonima",
        {"pergunta": "TJSP — Negativação indevida", "sessao": "sessao-anonima-teste-01"},
    )

    assert primeira["statusCode"] == 200
    corpo = json.loads(primeira["body"])
    assert corpo["consumiu"] is True
    assert corpo["tribunal"] == "TJSP"
    assert corpo["decisoes"][0]["processo"] == "1016147-06.2025.8.26.0068"
    assert "ATRASO DE VOO" in corpo["decisoes"][0]["ementa"]
    assert segunda["statusCode"] == 402
    assert "busca gratuita" in json.loads(segunda["body"])["erro"].lower() or "90%" in json.loads(segunda["body"])["erro"]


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
    assert "não consumiu" in corpo_vago["texto"]
    assert real["statusCode"] == 200
    assert json.loads(real["body"])["consumiu"] is True
    assert json.loads(real["body"])["tribunal"] == "TRT2"
    assert len(chamadas) == 1
