"""O membro sai do escritório. Volta a usar o plano da própria conta, se tiver."""

from tjsp_cjsg.casos_de_uso.assinatura.apoio import profile
from tjsp_cjsg.casos_de_uso.escritorio.apoio import tirar_membro
from tjsp_cjsg.dominio.gateway.repositorio import Store


class SairDoEscritorio:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "SairDoEscritorio":
        return SairDoEscritorio(repositorio)

    def executar(self, email: str) -> None:
        perfil = profile(self.repositorio, email)
        titular = str((perfil or {}).get("escritorio") or "")
        if not titular:
            raise ValueError("Esta conta não faz parte de um escritório.")
        tirar_membro(self.repositorio, titular, email)
