"""Cadastro da conta e abertura da sessão."""

from tjsp_cjsg.casos_de_uso.apoio import agora, tabela
from tjsp_cjsg.casos_de_uso.conta.apoio import abrir_sessao, email_valido, hash_senha, senha_valida
from tjsp_cjsg.dominio.entidade.termos import VERSAO
from tjsp_cjsg.dominio.erros import AuthError
from tjsp_cjsg.dominio.gateway.repositorio import Store


class CadastrarConta:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "CadastrarConta":
        return CadastrarConta(repositorio)

    def executar(self, email: str, senha: str, aceite: bool = False) -> str:
        if aceite is not True:
            raise AuthError("Aceite os termos e a política de privacidade para criar a conta.")
        address = email_valido(email)
        senha_valida(senha)
        salt, digest = hash_senha(senha)
        created = agora()
        saved = self.repositorio.put(
            {
                "pk": f"USER#{address}",
                "sk": "PROFILE",
                "email": address,
                "salt": salt,
                "passwordHash": digest,
                "createdAt": created,
                "termosVersao": VERSAO,
                "termosAceitosEm": created,
            },
            if_absent=True,
        )
        if not saved:
            raise AuthError("Já existe uma conta com este e-mail.", 409)
        return abrir_sessao(self.repositorio, address)


def signup(email: str, password: str, store: Store | None = None, *, aceite: bool = False) -> str:
    return CadastrarConta.criar(tabela(store)).executar(email, password, aceite)
