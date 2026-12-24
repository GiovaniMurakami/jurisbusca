"""Casos de uso da conta, com o repositório da composição."""

from tjsp_cjsg.casos_de_uso.conta.aceitar_termos import AceitarTermos
from tjsp_cjsg.casos_de_uso.conta.apagar_conta import ApagarConta
from tjsp_cjsg.casos_de_uso.conta.cadastrar_conta import CadastrarConta
from tjsp_cjsg.casos_de_uso.conta.confirmar_email import ConfirmarEmail
from tjsp_cjsg.casos_de_uso.conta.conexao import IdentificarConexao
from tjsp_cjsg.casos_de_uso.conta.entrar import Entrar
from tjsp_cjsg.casos_de_uso.conta.exigir_senha_nova import ExigirSenhaNova
from tjsp_cjsg.casos_de_uso.conta.exigir_termos import ExigirTermos
from tjsp_cjsg.casos_de_uso.conta.identificar_sessao import IdentificarSessao
from tjsp_cjsg.casos_de_uso.conta.ler_cortesia import LerCortesia
from tjsp_cjsg.casos_de_uso.conta.ler_termos import LerTermos
from tjsp_cjsg.casos_de_uso.conta.pedir_redefinicao import PedirRedefinicao
from tjsp_cjsg.casos_de_uso.conta.redefinir_senha import RedefinirSenha
from tjsp_cjsg.casos_de_uso.conta.reenviar_confirmacao import ReenviarConfirmacao
from tjsp_cjsg.casos_de_uso.conta.sair import Sair
from tjsp_cjsg.casos_de_uso.conta.trocar_senha import TrocarSenha
from tjsp_cjsg.composicao.repositorios import obter


def cadastrar_conta() -> CadastrarConta:
    return CadastrarConta.criar(obter())


def ler_cortesia() -> LerCortesia:
    return LerCortesia.criar(obter())


def entrar() -> Entrar:
    return Entrar.criar(obter())


def confirmar_email() -> ConfirmarEmail:
    return ConfirmarEmail.criar(obter())


def reenviar_confirmacao() -> ReenviarConfirmacao:
    return ReenviarConfirmacao.criar(obter())


def pedir_redefinicao() -> PedirRedefinicao:
    return PedirRedefinicao.criar(obter())


def redefinir_senha() -> RedefinirSenha:
    return RedefinirSenha.criar(obter())


def sair() -> Sair:
    return Sair.criar(obter())


def identificar_sessao() -> IdentificarSessao:
    return IdentificarSessao.criar(obter())


def identificar_conexao() -> IdentificarConexao:
    return IdentificarConexao.criar(obter())


def ler_termos() -> LerTermos:
    return LerTermos.criar(obter())


def aceitar_termos() -> AceitarTermos:
    return AceitarTermos.criar(obter())


def exigir_termos() -> ExigirTermos:
    return ExigirTermos.criar(obter())


def apagar_conta() -> ApagarConta:
    return ApagarConta.criar(obter())


def exigir_senha_nova() -> ExigirSenhaNova:
    return ExigirSenhaNova.criar(obter())


def trocar_senha() -> TrocarSenha:
    return TrocarSenha.criar(obter())
