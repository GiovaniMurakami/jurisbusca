"""O contador do site, com o repositório da composição. O painel que lê o contador fica no repositório jurisbusca-dashboard."""

from tjsp_cjsg.casos_de_uso.painel.registrar_evento import RegistrarEvento
from tjsp_cjsg.composicao.repositorios import obter


def registrar_evento() -> RegistrarEvento:
    return RegistrarEvento.criar(obter())
