"""O escritório é a assinatura do titular. Membros e convites ficam no perfil dele."""

from tjsp_cjsg.casos_de_uso.apoio import epoca
from tjsp_cjsg.casos_de_uso.assinatura.apoio import profile, vigente
from tjsp_cjsg.casos_de_uso.assinatura.titular import ESCRITORIO
from tjsp_cjsg.dominio.erros import AuthError
from tjsp_cjsg.dominio.gateway.repositorio import Store

PRAZO_DO_CONVITE = 7 * 24 * 60 * 60


def perfil_do_titular(table: Store, email: str) -> dict:
    """O perfil de quem paga o escritório. Só o titular gerencia membros e usuários."""
    item = profile(table, email)
    if item is None or item.get("plano") != ESCRITORIO or not vigente(item):
        raise AuthError("Esta conta não tem o plano Escritório.", 403)
    return item


def membros(table: Store, titular: str) -> list[dict]:
    return table.query_pk(f"USER#{titular}", "MEMBRO#")


def convites(table: Store, titular: str) -> list[dict]:
    agora = epoca()
    return [item for item in table.query_pk(f"USER#{titular}", "CONVITE#") if int(item.get("ttl") or 0) > agora]


def ocupados(table: Store, titular: str) -> int:
    """O titular, os membros e os convites ainda válidos."""
    return 1 + len(membros(table, titular)) + len(convites(table, titular))


def tirar_membro(table: Store, titular: str, email: str) -> None:
    table.delete(f"USER#{titular}", f"MEMBRO#{email}")
    perfil = profile(table, email)
    if perfil is not None and perfil.get("escritorio") == titular:
        perfil.pop("escritorio", None)
        table.put(perfil)


def tirar_convite(table: Store, titular: str, email: str) -> None:
    convite = table.get(f"USER#{titular}", f"CONVITE#{email}")
    if convite is None:
        return
    table.delete(f"CONVITE#{convite['chave']}", "CONVITE")
    table.delete(f"USER#{titular}", f"CONVITE#{email}")


def desfazer_escritorio(table: Store, email: str) -> None:
    """Ao apagar a conta: o titular desfaz o escritório; o membro sai do escritório em que está."""
    for membro in membros(table, email):
        tirar_membro(table, email, str(membro["email"]))
    for convite in table.query_pk(f"USER#{email}", "CONVITE#"):
        tirar_convite(table, email, str(convite["email"]))
    perfil = profile(table, email)
    dono = str((perfil or {}).get("escritorio") or "")
    if dono:
        tirar_membro(table, dono, email)
