"""Monta os casos de uso com o repositório da conta. Sem contêiner de injeção."""

from tjsp_cjsg.casos_de_uso.assinatura.casos import (
    AbrirCheckout,
    AlterarRenovacao,
    ExigirMensagem,
    ListarPlanos,
    ReceberEventoStripe,
    RegistrarMensagem,
    ResumirAssinatura,
)
from tjsp_cjsg.casos_de_uso.conta.casos import CadastrarConta, Entrar, IdentificarSessao, Sair
from tjsp_cjsg.casos_de_uso.conversa.casos import (
    ApagarConversa,
    ArquivarConversa,
    BuscarConversa,
    CompartilharConversa,
    CriarConversa,
    LerCompartilhamento,
    ListarConversas,
    RegistrarTroca,
    SessaoDoAgente,
    TrocarSessaoDoAgente,
)
from tjsp_cjsg.composicao.repositorios import obter


def cadastrar_conta() -> CadastrarConta:
    return CadastrarConta.criar(obter())


def entrar() -> Entrar:
    return Entrar.criar(obter())


def sair() -> Sair:
    return Sair.criar(obter())


def identificar_sessao() -> IdentificarSessao:
    return IdentificarSessao.criar(obter())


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


def listar_planos() -> ListarPlanos:
    return ListarPlanos.criar()


def resumir_assinatura() -> ResumirAssinatura:
    return ResumirAssinatura.criar(obter())


def exigir_mensagem() -> ExigirMensagem:
    return ExigirMensagem.criar(obter())


def registrar_mensagem() -> RegistrarMensagem:
    return RegistrarMensagem.criar(obter())


def abrir_checkout() -> AbrirCheckout:
    return AbrirCheckout.criar(obter())


def alterar_renovacao() -> AlterarRenovacao:
    return AlterarRenovacao.criar(obter())


def receber_evento_stripe() -> ReceberEventoStripe:
    return ReceberEventoStripe.criar(obter())
