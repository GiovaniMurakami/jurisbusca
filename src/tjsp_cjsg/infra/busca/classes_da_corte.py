"""A classe dita na conversa, lida conforme a corte: catálogo do e-SAJ no TJSP, siglas da Justiça do Trabalho no TRT."""

from __future__ import annotations

import re

from tjsp_cjsg.infra.busca.classes import CLASSES, _distance, _fold, _has_phrase, _longest, resolve_classe


# Classes da Justiça do Trabalho e as siglas que a consulta nacional aceita em classeProcesso.
# Sem sigla, a classe entra como termo. Dissídio coletivo fica de fora: na conversa ele é tema.
CLASSES_DO_TRABALHO: dict[str, tuple[str, ...]] = {
    "Recurso Ordinário": ("ROT", "RORSum"),
    "Recurso Ordinário Trabalhista": ("ROT",),
    "Recurso Ordinário em Rito Sumaríssimo": ("RORSum",),
    "Agravo de Petição": ("AP",),
    "Agravo de Instrumento": ("AIRO", "AIAP"),
    "Agravo de Instrumento em Recurso Ordinário": ("AIRO",),
    "Agravo de Instrumento em Agravo de Petição": ("AIAP",),
    "Ação Rescisória": ("AR",),
    "Agravo Regimental": ("AgRT",),
    "Mandado de Segurança": ("MSCiv", "MSCol"),
    "Habeas Corpus": ("HCCiv",),
    "Conflito de Competência": ("CCCiv",),
    "Remessa Necessária": ("RemNecRO", "RemNecTrab"),
    "Embargos de Declaração": (),
    "Agravo Interno": (),
}


def siglas_do_trabalho(nome: str) -> tuple[str, ...]:
    return CLASSES_DO_TRABALHO.get(nome, ())


def classe_filtra(nome: str, tribunal: str) -> bool:
    """No e-SAJ a classe vai pelo código da tabela do CNJ; no TRT, pela sigla. Nas outras cortes ela entra como termo."""
    from tjsp_cjsg.dominio.entidade.corte import ESAJ, TRTS
    from tjsp_cjsg.dominio.erros import SearchError

    if not nome:
        return False
    if (tribunal or "TJSP") in ESAJ:
        try:
            return bool(resolve_classe(nome)[0])
        except SearchError:
            return False
    return tribunal in TRTS and bool(siglas_do_trabalho(nome))


def classe_da_corte(texto: str, tribunal: str = "TJSP") -> str:
    """O nome da classe dita na frase, ou vazio. No TJSP só vale o catálogo do e-SAJ, que vira código na busca."""
    from tjsp_cjsg.dominio.erros import SearchError

    fora_do_tjsp = (tribunal or "TJSP") != "TJSP"
    if fora_do_tjsp:
        trabalhista = _classe_do_trabalho(texto)
        if trabalhista:
            return trabalhista
    do_catalogo = _classe_do_catalogo(texto)
    if do_catalogo:
        return do_catalogo
    try:
        _codigo, nome = resolve_classe(texto)
    except SearchError:
        return ""
    if fora_do_tjsp:
        # Fora do TJSP a classe vira termo; prefixo e erro de digitação trocariam um tema por outra classe.
        dito = _fold(" ".join(texto.split()))
        if _fold(nome) != dito and not _has_phrase(dito, _fold(nome)):
            return ""
    return nome


_LIGACAO = {"de", "da", "do", "das", "dos", "em", "e"}


def _sem_ligacao(texto: str) -> str:
    """A leitura da frase tira as palavras de ligação: agravo de petição chega como agravo petição."""
    return " ".join(palavra for palavra in _fold(texto).split() if palavra not in _LIGACAO)


_ROTULO = re.compile(r"^(?:(?:so|apenas|somente|na|a|da)\s+)*classes?\s+")


def _dito(texto: str) -> str:
    """A frase sem palavras de ligação e sem o rótulo: classe embargos de declaração chega como embargos declaracao."""
    return _ROTULO.sub("", _sem_ligacao(texto.strip().strip(".,;:")))


def _classe_do_catalogo(texto: str) -> str:
    """O nome no catálogo do e-SAJ, quando um único código corresponde à frase."""
    dito = _dito(texto)
    if not dito:
        return ""
    iguais = [item for item in CLASSES if _sem_ligacao(item[1]) == dito]
    if len(iguais) == 1:
        return iguais[0][1]
    if iguais:
        return ""
    contidas = [item for item in CLASSES if len(item[1]) >= 8 and _has_phrase(dito, _sem_ligacao(item[1]))]
    contidas = _longest(contidas)
    return contidas[0][1] if len(contidas) == 1 else ""


def _classe_do_trabalho(texto: str) -> str:
    dito = _dito(texto)
    if not dito:
        return ""
    for nome in CLASSES_DO_TRABALHO:
        if _sem_ligacao(nome) == dito:
            return nome
    contidas = [nome for nome in CLASSES_DO_TRABALHO if _has_phrase(dito, _sem_ligacao(nome))]
    if contidas:
        return max(contidas, key=len)
    proximas = [nome for nome in CLASSES_DO_TRABALHO if len(nome) >= 10 and _distance(dito, _sem_ligacao(nome)) <= 2]
    return proximas[0] if len(proximas) == 1 else ""
