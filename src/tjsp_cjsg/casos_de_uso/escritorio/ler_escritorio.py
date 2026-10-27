"""O escritório visto pela conta: o titular vê membros, convites e vagas; o membro vê quem paga."""

from tjsp_cjsg.casos_de_uso.assinatura.titular import ESCRITORIO, titular
from tjsp_cjsg.casos_de_uso.escritorio.apoio import convites, membros, ocupados
from tjsp_cjsg.dominio.gateway.repositorio import Store


class LerEscritorio:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "LerEscritorio":
        return LerEscritorio(repositorio)

    def executar(self, email: str) -> dict | None:
        dono, perfil = titular(self.repositorio, email)
        if perfil is None or perfil.get("plano") != ESCRITORIO:
            return None
        if dono != email:
            return {"papel": "membro", "titular": dono}
        usuarios = int(perfil.get("usuarios") or 1)
        return {
            "papel": "titular",
            "titular": dono,
            "usuarios": usuarios,
            "vagas": max(usuarios - ocupados(self.repositorio, dono), 0),
            "membros": sorted(
                ({"email": str(item["email"]), "desde": str(item.get("desde") or "")} for item in membros(self.repositorio, dono)),
                key=lambda item: item["email"],
            ),
            "convites": sorted(
                ({"email": str(item["email"]), "enviado": str(item.get("enviado") or "")} for item in convites(self.repositorio, dono)),
                key=lambda item: item["email"],
            ),
        }
