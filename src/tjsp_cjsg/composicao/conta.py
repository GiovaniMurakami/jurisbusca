"""Casos de uso da conta, com o repositório da composição."""

from tjsp_cjsg.casos_de_uso.conta.aceitar_termos import AceitarTermos
from tjsp_cjsg.casos_de_uso.conta.apagar_conta import ApagarConta
from tjsp_cjsg.casos_de_uso.conta.cadastrar_conta import CadastrarConta
from tjsp_cjsg.casos_de_uso.conta.entrar import Entrar
from tjsp_cjsg.casos_de_uso.conta.exigir_termos import ExigirTermos
from tjsp_cjsg.casos_de_uso.conta.identificar_sessao import IdentificarSessao
from tjsp_cjsg.casos_de_uso.conta.ler_termos import LerTermos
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


def ler_termos() -> LerTermos:
    return LerTermos.criar(obter())


def aceitar_termos() -> AceitarTermos:
    return AceitarTermos.criar(obter())


def exigir_termos() -> ExigirTermos:
    return ExigirTermos.criar(obter())


def apagar_conta() -> ApagarConta:
    return ApagarConta.criar(obter())
