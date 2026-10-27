"""Conta criada pela equipe, com senha provisória: entra sem confirmar o e-mail e troca a senha no primeiro acesso."""

from tjsp_cjsg.casos_de_uso.apoio import agora
from tjsp_cjsg.casos_de_uso.conta.apoio import email_valido, hash_senha, senha_valida
from tjsp_cjsg.dominio.erros import AuthError
from tjsp_cjsg.dominio.gateway.repositorio import Store

FIM_DO_BYPASS = "2099-01-01T00:00:00+00:00"


class CriarContaProvisoria:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "CriarContaProvisoria":
        return CriarContaProvisoria(repositorio)

    def executar(self, email: str, senha: str, *, bypass: bool = False) -> str:
        """Os termos ficam sem aceite: a pessoa aceita depois de trocar a senha."""
        address = email_valido(email)
        senha_valida(senha)
        salt, digest = hash_senha(senha)
        perfil = {
            "pk": f"USER#{address}",
            "sk": "PROFILE",
            "email": address,
            "salt": salt,
            "passwordHash": digest,
            "createdAt": agora(),
            "emailVerificado": True,
            "trocarSenha": True,
        }
        if bypass:
            perfil.update(plano="bypass", franquia="ilimitado", periodoFim=FIM_DO_BYPASS)
        if not self.repositorio.put(perfil, if_absent=True):
            raise AuthError("Já existe uma conta com este e-mail.", 409)
        return address
