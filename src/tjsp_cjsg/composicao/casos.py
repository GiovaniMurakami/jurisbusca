"""Monta os casos de uso com o repositório da conta. Sem contêiner de injeção."""

from tjsp_cjsg.composicao.assinatura import (
    abrir_checkout,
    alterar_renovacao,
    exigir_mensagem,
    listar_planos,
    receber_evento_stripe,
    registrar_mensagem,
    resumir_assinatura,
)
from tjsp_cjsg.composicao.conta import cadastrar_conta, entrar, identificar_sessao, sair
from tjsp_cjsg.composicao.conversa import (
    apagar_conversa,
    arquivar_conversa,
    buscar_conversa,
    compartilhar_conversa,
    criar_conversa,
    ler_compartilhamento,
    listar_conversas,
    registrar_troca,
    sessao_do_agente,
    trocar_sessao_do_agente,
)

__all__ = [
    "abrir_checkout",
    "alterar_renovacao",
    "apagar_conversa",
    "arquivar_conversa",
    "buscar_conversa",
    "cadastrar_conta",
    "compartilhar_conversa",
    "criar_conversa",
    "entrar",
    "exigir_mensagem",
    "identificar_sessao",
    "ler_compartilhamento",
    "listar_conversas",
    "listar_planos",
    "receber_evento_stripe",
    "registrar_mensagem",
    "registrar_troca",
    "resumir_assinatura",
    "sair",
    "sessao_do_agente",
    "trocar_sessao_do_agente",
]
