"""Quem paga as mensagens de uma conta: o escritório de que ela é membro, ou a própria conta."""

from tjsp_cjsg.casos_de_uso.assinatura.apoio import profile, vigente
from tjsp_cjsg.casos_de_uso.assinatura.gratis import conceder_gratis
from tjsp_cjsg.casos_de_uso.assinatura.sincronizar import puxar
from tjsp_cjsg.dominio.entidade.plano import PLANOS, Plano
from tjsp_cjsg.dominio.gateway.repositorio import Store

ESCRITORIO = "escritorio"


def titular(table: Store, email: str) -> tuple[str, dict | None]:
    """O e-mail e o perfil que contam a franquia. Um membro usa o escritório enquanto o plano dele vale.

    Sem plano pago vigente, nem no Stripe, a conta fica no plano grátis.
    """
    item = profile(table, email)
    if item is None:
        return email, None
    dono = str(item.get("escritorio") or "")
    if dono and dono != email and table.get(f"USER#{dono}", f"MEMBRO#{email}") is not None:
        perfil = profile(table, dono)
        if perfil is not None and perfil.get("plano") == ESCRITORIO and not vigente(perfil):
            puxar(dono, table)
            perfil = profile(table, dono)
        if perfil is not None and perfil.get("plano") == ESCRITORIO and vigente(perfil):
            return dono, perfil
    if not vigente(item):
        puxar(email, table)
        item = profile(table, email)
        if item is not None and not vigente(item):
            item = conceder_gratis(table, item)
    return email, item


def plano_vigente(table: Store, email: str) -> Plano | None:
    _dono, item = titular(table, email)
    if item is None or not vigente(item):
        return None
    return PLANOS.get(str(item.get("plano") or ""))
