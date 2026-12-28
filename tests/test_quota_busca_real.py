"""A franquia só cai quando a busca no tribunal de fato roda."""

import json

from tjsp_cjsg.store import MemoryStore, get_store, set_store

from tests.apoio import criar_conta, pedir


def setup_function():
    set_store(MemoryStore())


def _usadas(email: str) -> int:
    return int(get_store().get(f"USER#{email}", "PROFILE").get("usadas") or 0)


def test_filtro_e_conversa_nao_descontam_cota_mas_busca_real_desconta(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    chamadas = []

    def responder(pergunta, sessao, documento=""):
        del sessao, documento
        chamadas.append(pergunta)
        return "Para afinar a busca, diga o período ou a classe."

    def busca(params, **_kwargs):
        return {
            "total": 3,
            "busca_ampla": False,
            "filtros": {"ementa": params.ementa, "inicio": params.inicio, "fim": params.fim},
            "decisoes": [
                {
                    "processo": "1500079-71.2025.8.26.0116",
                    "classe": "Apelação Criminal",
                    "orgao_julgador": "4ª Câmara de Direito Criminal",
                    "data_julgamento": "23/10/2024",
                    "ementa": "EMBRIAGUEZ AO VOLANTE.",
                    "link": "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=1&cdForo=116",
                }
            ],
        }

    monkeypatch.setattr("tjsp_cjsg.chat.perguntar", responder)
    monkeypatch.setattr("tjsp_cjsg.infra.api.leitura.search", busca)
    token = criar_conta("quota@example.com")
    conversation_id = json.loads(pedir("POST", "/conversations", cookie=token)["body"])["id"]

    filtro = pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "embriaguez"},
        cookie=token,
    )
    assert filtro["statusCode"] == 200
    corpo_filtro = json.loads(filtro["body"])
    assert corpo_filtro["consumiuBusca"] is False
    assert "não consumiu" not in corpo_filtro["mensagens"][-1]["texto"]
    assert _usadas("quota@example.com") == 0

    pesquisa = pedir(
        "POST",
        f"/conversations/{conversation_id}/messages",
        {"pergunta": "pesquisar embriaguez em 2024"},
        cookie=token,
    )
    assert pesquisa["statusCode"] == 200
    corpo = json.loads(pesquisa["body"])
    assert corpo["consumiuBusca"] is True
    assert "EMBRIAGUEZ AO VOLANTE." in corpo["mensagens"][-1]["texto"]
    assert _usadas("quota@example.com") == 1
    assert chamadas == []
