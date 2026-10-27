"""Casos de uso do escritório, com o repositório da composição."""

from tjsp_cjsg.casos_de_uso.escritorio.aceitar_convite import AceitarConvite
from tjsp_cjsg.casos_de_uso.escritorio.alterar_usuarios import AlterarUsuarios
from tjsp_cjsg.casos_de_uso.escritorio.convidar_membro import ConvidarMembro
from tjsp_cjsg.casos_de_uso.escritorio.ler_escritorio import LerEscritorio
from tjsp_cjsg.casos_de_uso.escritorio.remover_membro import RemoverMembro
from tjsp_cjsg.casos_de_uso.escritorio.sair_do_escritorio import SairDoEscritorio
from tjsp_cjsg.composicao.repositorios import obter


def ler_escritorio() -> LerEscritorio:
    return LerEscritorio.criar(obter())


def convidar_membro() -> ConvidarMembro:
    return ConvidarMembro.criar(obter())


def aceitar_convite() -> AceitarConvite:
    return AceitarConvite.criar(obter())


def remover_membro() -> RemoverMembro:
    return RemoverMembro.criar(obter())


def sair_do_escritorio() -> SairDoEscritorio:
    return SairDoEscritorio.criar(obter())


def alterar_usuarios() -> AlterarUsuarios:
    return AlterarUsuarios.criar(obter())
