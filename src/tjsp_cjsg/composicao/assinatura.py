"""Casos de uso da assinatura, com o repositório da composição."""

from tjsp_cjsg.casos_de_uso.assinatura.abrir_checkout import AbrirCheckout
from tjsp_cjsg.casos_de_uso.assinatura.alterar_renovacao import AlterarRenovacao
from tjsp_cjsg.casos_de_uso.assinatura.exigir_mensagem import ExigirMensagem
from tjsp_cjsg.casos_de_uso.assinatura.exigir_recurso import ExigirRecurso
from tjsp_cjsg.casos_de_uso.assinatura.ler_consumo import LerConsumo
from tjsp_cjsg.casos_de_uso.assinatura.listar_planos import ListarPlanos
from tjsp_cjsg.casos_de_uso.assinatura.receber_evento import ReceberEventoStripe
from tjsp_cjsg.casos_de_uso.assinatura.registrar_mensagem import RegistrarMensagem
from tjsp_cjsg.casos_de_uso.assinatura.resumir_assinatura import ResumirAssinatura
from tjsp_cjsg.casos_de_uso.assinatura.sincronizar_assinatura import SincronizarAssinatura
from tjsp_cjsg.composicao.repositorios import obter


def listar_planos() -> ListarPlanos:
    return ListarPlanos.criar()


def resumir_assinatura() -> ResumirAssinatura:
    return ResumirAssinatura.criar(obter())


def exigir_mensagem() -> ExigirMensagem:
    return ExigirMensagem.criar(obter())


def registrar_mensagem() -> RegistrarMensagem:
    return RegistrarMensagem.criar(obter())


def ler_consumo() -> LerConsumo:
    return LerConsumo.criar(obter())


def sincronizar_assinatura() -> SincronizarAssinatura:
    return SincronizarAssinatura.criar(obter())


def abrir_checkout() -> AbrirCheckout:
    return AbrirCheckout.criar(obter())


def alterar_renovacao() -> AlterarRenovacao:
    return AlterarRenovacao.criar(obter())


def receber_evento_stripe() -> ReceberEventoStripe:
    return ReceberEventoStripe.criar(obter())


def exigir_recurso() -> ExigirRecurso:
    return ExigirRecurso.criar(obter())
