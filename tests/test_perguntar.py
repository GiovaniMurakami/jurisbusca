import json

from tjsp_cjsg.chat import perguntar


def test_perguntar_writes_from_the_decisions_and_drops_the_model_text(monkeypatch):
    numero = "1000772-24.2025.8.26.0695"
    payload = json.dumps(
        {
            "total": 1676,
            "busca_ampla": True,
            "filtros": {"ementa": "dano moral", "comarca": "0655"},
            "decisoes": [
                {
                    "processo": numero,
                    "ementa": "DANO MORAL. Seguro de vida. Contratação eletrônica.",
                    "classe": "Embargos de Declaração Cível",
                    "comarca": "Nazaré Paulista",
                    "data_julgamento": "24/10/2026",
                    "link": "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=1&cdForo=695&casChecked=true",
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
                    {
                        "contentBlockDelta": {
                            "contentBlockIndex": 0,
                            "delta": {"toolResult": [{"text": payload}]},
                        }
                    },
                    {
                        "contentBlockDelta": {
                            "contentBlockIndex": 0,
                            "delta": {
                                "text": (
                                    "Filtrei pela comarca de Nazaré Paulista (0655) "
                                    "e encontrei 1676 decisões."
                                )
                            },
                        }
                    },
                    {"messageStop": {"stopReason": "end_turn"}},
                ]
            }

    monkeypatch.setenv("HARNESS_ARN", "arn:test")
    texto = perguntar("e as de nazare paulista então?", "s" * 33, client=Client())

    assert "Filtrei pela comarca" not in texto
    assert "(0655)" not in texto
    assert f"Processo: {numero}" in texto
    assert "Ementa: DANO MORAL. Seguro de vida. Contratação eletrônica." in texto
    assert "A busca é ampla." in texto
    assert "1.676" in texto
    assert "- Comarca" not in texto
    assert "- Período" in texto
    assert texto.count("Próximos passos") == 1


def test_an_empty_later_page_returns_the_first_page_with_decisions(monkeypatch):
    numero = "1001635-72.2023.8.26.0590"
    vazia = json.dumps(
        {
            "total": 37,
            "busca_ampla": False,
            "filtros": {"ementa": "conta banida plataforma whatsapp", "pagina": 3},
            "decisoes": [],
        }
    )

    class Client:
        def invoke_harness(self, **kwargs):
            del kwargs
            return {
                "stream": [
                    {
                        "contentBlockDelta": {
                            "contentBlockIndex": 0,
                            "delta": {"toolResult": [{"text": vazia}]},
                        }
                    },
                    {
                        "contentBlockDelta": {
                            "contentBlockIndex": 0,
                            "delta": {"text": "A consulta não encontrou julgados com esses filtros nesta página."},
                        }
                    },
                    {"messageStop": {"stopReason": "end_turn"}},
                ]
            }

    def busca(params, **_kwargs):
        assert params.pagina == 1
        assert params.ementa == "conta banida plataforma whatsapp"
        return {
            "total": 37,
            "busca_ampla": False,
            "filtros": {"ementa": params.ementa},
            "decisoes": [
                {
                    "processo": numero,
                    "ementa": "BANIMENTO DE CONTA. WhatsApp.",
                    "classe": "Apelação Cível",
                    "data_julgamento": "11/03/2026",
                    "link": "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=1&cdForo=100&casChecked=true",
                }
            ],
        }

    monkeypatch.setenv("HARNESS_ARN", "arn:test")
    monkeypatch.setattr("tjsp_cjsg.infra.api.leitura.search", busca)
    texto = perguntar("whatsapp", "s" * 33, client=Client())

    assert "nesta página" not in texto
    assert f"Processo: {numero}" in texto
    assert "BANIMENTO DE CONTA. WhatsApp." in texto
    assert "37" in texto


def test_a_requested_next_page_keeps_its_decisions(monkeypatch):
    from tjsp_cjsg.infra.api.leitura import primeira_pagina

    called = []
    monkeypatch.setattr("tjsp_cjsg.infra.api.leitura.search", lambda *args, **kwargs: called.append(args))
    consulta = {
        "decisoes": [{"processo": "2290737-94.2024.8.26.0000"}],
        "total": 85,
        "mostradas": 1,
        "filtros": {"ementa": "conta banida plataforma", "pagina": 2},
        "busca_ampla": True,
    }

    assert primeira_pagina("próxima página", consulta) is consulta
    assert called == []


def test_perguntar_keeps_the_model_text_when_no_decision_arrives(monkeypatch):
    class Client:
        def invoke_harness(self, **kwargs):
            del kwargs
            return {
                "stream": [
                    {
                        "contentBlockDelta": {
                            "contentBlockIndex": 0,
                            "delta": {"text": "O tribunal não devolveu julgados."},
                        }
                    },
                    {"messageStop": {"stopReason": "end_turn"}},
                ]
            }

    monkeypatch.setenv("HARNESS_ARN", "arn:test")
    texto = perguntar("dano moral", "s" * 33, client=Client())

    assert texto == "O tribunal não devolveu julgados."


def test_perguntar_builds_the_answer_when_generation_hits_the_limit(monkeypatch):
    numero = "1532139-23.2023.8.26.0228"
    payload = json.dumps(
        {
            "total": 12108,
            "filtros": {"ementa": "roubo"},
            "decisoes": [
                {
                    "processo": numero,
                    "ementa": "APELAÇÃO CRIMINAL. Roubo tentado.",
                    "classe": "Apelação Criminal",
                    "link": "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=1&cdForo=0&casChecked=true",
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
                    {
                        "contentBlockDelta": {
                            "contentBlockIndex": 0,
                            "delta": {"toolResult": [{"text": payload[:500]}, {"text": payload[500:]}]},
                        }
                    },
                    {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"text": "corta no meio"}}},
                    {"messageStop": {"stopReason": "max_tokens"}},
                ]
            }

    monkeypatch.setenv("HARNESS_ARN", "arn:test")
    texto = perguntar("roubo", "s" * 33, client=Client())

    assert "longa demais" not in texto
    assert "corta no meio" not in texto
    assert f"Processo: {numero}" in texto
    assert "Ementa: APELAÇÃO CRIMINAL. Roubo tentado." in texto
    assert "A consulta encontrou 12.108 julgados." in texto


def test_perguntar_keeps_a_full_page_when_the_model_hits_the_token_limit(monkeypatch):
    decisoes = [
        {
            "processo": f"{numero:07d}-00.2024.8.26.0100",
            "classe": "Apelação Criminal",
            "relator": "Ana Lima",
            "orgao_julgador": "1ª Câmara de Direito Criminal",
            "data_julgamento": "02/03/2024",
            "ementa": f"EMBRIAGUEZ AO VOLANTE {numero}. " + "Prova pericial firme e coerente. " * 70,
            "link": f"https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao={numero}&cdForo=0&casChecked=true",
        }
        for numero in range(1, 21)
    ]
    payload = json.dumps(
        {"total": 15906, "busca_ampla": True, "filtros": {"ementa": "embriaguez volante"}, "decisoes": decisoes},
        ensure_ascii=False,
    )
    pedacos = [payload[inicio : inicio + 4000] for inicio in range(0, len(payload), 4000)]

    class Client:
        def invoke_harness(self, **kwargs):
            del kwargs
            return {
                "stream": [
                    *(
                        {"contentBlockDelta": {"contentBlockIndex": 0, "delta": {"toolResult": [{"text": pedaco}]}}}
                        for pedaco in pedacos
                    ),
                    {"contentBlockDelta": {"contentBlockIndex": 1, "delta": {"text": "Processo: 0000001 corta"}}},
                    {"messageStop": {"stopReason": "max_tokens"}},
                ]
            }

    monkeypatch.setenv("HARNESS_ARN", "arn:test")
    texto = perguntar("embriaguez volante", "s" * 33, client=Client())

    assert len(payload) > 40000
    assert "corta" not in texto
    assert texto.count("Processo:") == 20
    for numero in range(1, 21):
        assert f"EMBRIAGUEZ AO VOLANTE {numero}." in texto
    assert "A busca é ampla." in texto
    assert "15.906" in texto
    assert texto.count("Próximos passos") == 1


def test_perguntar_recovers_when_the_stream_breaks_the_tool_json(monkeypatch):
    numero = "1532139-23.2023.8.26.0228"
    payload = json.dumps(
        {
            "total": 80,
            "busca_ampla": True,
            "filtros": {"ementa": "roubo"},
            "decisoes": [
                {"processo": numero, "ementa": "APELAÇÃO CRIMINAL. Roubo tentado."},
                {"processo": "0000000-00.2024.8.26.0000", "ementa": "SEGUNDA cortada"},
            ],
        },
        ensure_ascii=False,
    )
    parcial = payload[: payload.rfind("SEGUNDA") + 4]

    class Client:
        def invoke_harness(self, **kwargs):
            del kwargs

            def stream():
                yield {
                    "contentBlockDelta": {
                        "contentBlockIndex": 0,
                        "delta": {"toolResult": [{"text": parcial}]},
                    }
                }
                raise RuntimeError("The maximum token limit was reached")

            return {"stream": stream()}

    monkeypatch.setenv("HARNESS_ARN", "arn:test")
    texto = perguntar("roubo", "s" * 33, client=Client())

    assert "longa demais" not in texto
    assert f"Ementa: APELAÇÃO CRIMINAL. Roubo tentado." in texto
    assert "A busca é ampla." in texto
    assert texto.count("Próximos passos") == 1
