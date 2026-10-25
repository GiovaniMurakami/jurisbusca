"""Cadastro da conta. A sessão só abre depois da confirmação do e-mail."""

from tjsp_cjsg.casos_de_uso.apoio import agora, tabela
from tjsp_cjsg.casos_de_uso.conta.apoio import email_valido, hash_senha, senha_valida
from tjsp_cjsg.casos_de_uso.conta.link import apagar_link, gravar_link
from tjsp_cjsg.casos_de_uso.conta.mensagem import html_confirmacao, pagina, texto_confirmacao
from tjsp_cjsg.dominio.entidade.termos import VERSAO
from tjsp_cjsg.dominio.erros import AuthError
from tjsp_cjsg.dominio.gateway.correio import Correio
from tjsp_cjsg.dominio.gateway.repositorio import Store


class CadastrarConta:
    def __init__(self, repositorio: Store, correio: Correio) -> None:
        self.repositorio = repositorio
        self.correio = correio

    @staticmethod
    def criar(repositorio: Store, correio: Correio | None = None) -> "CadastrarConta":
        from tjsp_cjsg.infra.ses.correio import obter

        return CadastrarConta(repositorio, correio or obter())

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
                "emailVerificado": False,
            },
            if_absent=True,
        )
        if not saved:
            raise AuthError("Já existe uma conta com este e-mail.", 409)
        token = gravar_link(self.repositorio, address, "confirmacao")
        link = pagina("/confirmar", token)
        try:
            self.correio.enviar(
                address,
                "Confirme sua conta no JurisBusca",
                texto_confirmacao(link),
                html_confirmacao(link),
            )
        except AuthError:
            apagar_link(self.repositorio, address, "confirmacao")
            self.repositorio.delete(f"USER#{address}", "PROFILE")
            raise
        return address


def signup(email: str, password: str, store: Store | None = None, *, aceite: bool = False) -> str:
    return CadastrarConta.criar(tabela(store)).executar(email, password, aceite)
