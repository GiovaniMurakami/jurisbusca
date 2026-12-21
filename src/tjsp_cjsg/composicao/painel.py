"""O contador do site e os feedbacks, com o repositório da composição. O painel que lê a tabela fica em jurisbusca-dashboard."""

from tjsp_cjsg.casos_de_uso.painel.registrar_evento import RegistrarEvento
from tjsp_cjsg.casos_de_uso.painel.registrar_feedback import RegistrarFeedback
from tjsp_cjsg.composicao.repositorios import obter


def registrar_evento() -> RegistrarEvento:
    return RegistrarEvento.criar(obter())


def registrar_feedback() -> RegistrarFeedback:
    return RegistrarFeedback.criar(obter())
