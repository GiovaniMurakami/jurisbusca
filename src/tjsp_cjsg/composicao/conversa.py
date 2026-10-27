"""Casos de uso da conversa, com o repositório da composição."""

from tjsp_cjsg.casos_de_uso.conversa.andamento import LerAndamento, RegistrarAndamento
from tjsp_cjsg.casos_de_uso.conversa.apagar_conversa import ApagarConversa
from tjsp_cjsg.casos_de_uso.conversa.arquivar_conversa import ArquivarConversa
from tjsp_cjsg.casos_de_uso.conversa.buscar_conversa import BuscarConversa
from tjsp_cjsg.casos_de_uso.conversa.compartilhar_conversa import CompartilharConversa
from tjsp_cjsg.casos_de_uso.conversa.criar_conversa import CriarConversa
from tjsp_cjsg.casos_de_uso.conversa.ler_compartilhamento import LerCompartilhamento
from tjsp_cjsg.casos_de_uso.conversa.listar_conversas import ListarConversas
from tjsp_cjsg.casos_de_uso.conversa.registrar_troca import RegistrarTroca
from tjsp_cjsg.casos_de_uso.conversa.sessao_do_agente import SessaoDoAgente
from tjsp_cjsg.casos_de_uso.conversa.trocar_sessao_do_agente import TrocarSessaoDoAgente
from tjsp_cjsg.composicao.repositorios import obter


def listar_conversas() -> ListarConversas:
    return ListarConversas.criar(obter())


def criar_conversa() -> CriarConversa:
    return CriarConversa.criar(obter())


def buscar_conversa() -> BuscarConversa:
    return BuscarConversa.criar(obter())


def apagar_conversa() -> ApagarConversa:
    return ApagarConversa.criar(obter())


def arquivar_conversa() -> ArquivarConversa:
    return ArquivarConversa.criar(obter())


def compartilhar_conversa() -> CompartilharConversa:
    return CompartilharConversa.criar(obter())


def ler_compartilhamento() -> LerCompartilhamento:
    return LerCompartilhamento.criar(obter())


def registrar_troca() -> RegistrarTroca:
    return RegistrarTroca.criar(obter())


def sessao_do_agente() -> SessaoDoAgente:
    return SessaoDoAgente.criar(obter())


def trocar_sessao_do_agente() -> TrocarSessaoDoAgente:
    return TrocarSessaoDoAgente.criar(obter())


def registrar_andamento() -> RegistrarAndamento:
    return RegistrarAndamento.criar(obter())


def ler_andamento() -> LerAndamento:
    return LerAndamento.criar(obter())
