"""Troca a senha com a senha atual. Tira a marca da senha provisória e encerra as outras sessões."""

from tjsp_cjsg.casos_de_uso.conta.apoio import abrir_sessao, encerrar_sessoes, hash_senha, senha_confere, senha_valida
from tjsp_cjsg.casos_de_uso.conta.conexao import encerrar_conexao
from tjsp_cjsg.dominio.erros import AuthError
from tjsp_cjsg.dominio.gateway.repositorio import Store


class TrocarSenha:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "TrocarSenha":
        return TrocarSenha(repositorio)

    def executar(self, email: str, atual: str, nova: str) -> str:
        profile = self.repositorio.get(f"USER#{email}", "PROFILE")
        if profile is None or not senha_confere(atual, profile):
            raise AuthError("A senha atual não confere.", 401)
        senha_valida(nova)
        if nova == atual:
            raise AuthError("Escolha uma senha diferente da atual.")
        salt, digest = hash_senha(nova)
        profile["salt"] = salt
        profile["passwordHash"] = digest
        profile.pop("trocarSenha", None)
        self.repositorio.put(profile)
        encerrar_sessoes(self.repositorio, email)
        encerrar_conexao(self.repositorio, email)
        return abrir_sessao(self.repositorio, email)
