"""Casos de uso do painel, com o repositório e o pagamento da composição."""

from tjsp_cjsg.casos_de_uso.painel.registrar_evento import RegistrarEvento
from tjsp_cjsg.casos_de_uso.painel.resumir_painel import ResumirPainel
from tjsp_cjsg.composicao.repositorios import obter
from tjsp_cjsg.composicao.servicos import pagamento


def registrar_evento() -> RegistrarEvento:
    return RegistrarEvento.criar(obter())


def resumir_painel() -> ResumirPainel:
    return ResumirPainel.criar(obter(), pagamento())
