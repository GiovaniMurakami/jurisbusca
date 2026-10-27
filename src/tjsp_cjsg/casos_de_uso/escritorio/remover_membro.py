"""O titular tira um membro ou cancela um convite; a vaga volta a ficar livre."""

from tjsp_cjsg.casos_de_uso.escritorio.apoio import perfil_do_titular, tirar_convite, tirar_membro
from tjsp_cjsg.dominio.gateway.repositorio import Store


class RemoverMembro:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "RemoverMembro":
        return RemoverMembro(repositorio)

    def executar(self, titular: str, email: str) -> None:
        perfil_do_titular(self.repositorio, titular)
        alvo = email.strip().lower()
        if alvo == titular:
            raise ValueError("O titular não sai do próprio escritório. Para encerrar, cancele a renovação.")
        tirar_membro(self.repositorio, titular, alvo)
        tirar_convite(self.repositorio, titular, alvo)
