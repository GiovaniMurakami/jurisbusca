"""Casos de uso da conta, com o repositório da composição."""

from tjsp_cjsg.casos_de_uso.conta.cadastrar_conta import CadastrarConta
from tjsp_cjsg.casos_de_uso.conta.entrar import Entrar
from tjsp_cjsg.casos_de_uso.conta.identificar_sessao import IdentificarSessao
from tjsp_cjsg.casos_de_uso.conta.sair import Sair
from tjsp_cjsg.composicao.repositorios import obter


def cadastrar_conta() -> CadastrarConta:
    return CadastrarConta.criar(obter())


def entrar() -> Entrar:
    return Entrar.criar(obter())


def sair() -> Sair:
    return Sair.criar(obter())


def identificar_sessao() -> IdentificarSessao:
    return IdentificarSessao.criar(obter())
