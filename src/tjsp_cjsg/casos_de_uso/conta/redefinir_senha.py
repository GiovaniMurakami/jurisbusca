"""Troca a senha a partir do link e encerra as sessões antigas."""

from tjsp_cjsg.casos_de_uso.conta.apoio import abrir_sessao, encerrar_sessoes, hash_senha, senha_valida
from tjsp_cjsg.casos_de_uso.conta.conexao import encerrar_conexao
from tjsp_cjsg.casos_de_uso.conta.link import consumir_link
from tjsp_cjsg.dominio.erros import AuthError
from tjsp_cjsg.dominio.gateway.repositorio import Store


class RedefinirSenha:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "RedefinirSenha":
        return RedefinirSenha(repositorio)

    def executar(self, token: str, senha: str) -> tuple[str, str]:
        senha_valida(senha)
        address = consumir_link(self.repositorio, token, "senha")
        profile = self.repositorio.get(f"USER#{address}", "PROFILE")
        if profile is None:
            raise AuthError("Este link não vale mais. Peça outro.")
        salt, digest = hash_senha(senha)
        profile["salt"] = salt
        profile["passwordHash"] = digest
        profile["emailVerificado"] = True
        profile.pop("trocarSenha", None)
        self.repositorio.put(profile)
        encerrar_sessoes(self.repositorio, address)
        encerrar_conexao(self.repositorio, address)
        return address, abrir_sessao(self.repositorio, address)
