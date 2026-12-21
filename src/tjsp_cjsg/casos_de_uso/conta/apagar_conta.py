"""Apaga a conta, as conversas, as sessões e o cliente no Stripe."""

from tjsp_cjsg.casos_de_uso.conta.apoio import digest, encerrar_sessoes, senha_confere
from tjsp_cjsg.casos_de_uso.conta.conexao import encerrar_conexao
from tjsp_cjsg.casos_de_uso.conversa.apagar_conversa import ApagarConversa
from tjsp_cjsg.dominio.erros import AuthError
from tjsp_cjsg.dominio.gateway.repositorio import Store


class ApagarConta:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "ApagarConta":
        return ApagarConta(repositorio)

    def executar(self, email: str, senha: str, token: str) -> None:
        item = self.repositorio.get(f"USER#{email}", "PROFILE")
        if item is None or not senha_confere(senha, item):
            raise AuthError("A senha não confere.", 401)
        cliente = str(item.get("stripeCustomerId") or "")
        if cliente:
            self._encerrar_pagamento(cliente)
        from tjsp_cjsg.casos_de_uso.escritorio.apoio import desfazer_escritorio

        desfazer_escritorio(self.repositorio, email)
        apagar = ApagarConversa.criar(self.repositorio)
        for conversa in self.repositorio.query_pk(f"USER#{email}", "CONV#"):
            apagar.executar(email, str(conversa["id"]))
        for consumo in self.repositorio.query_pk(f"USER#{email}", "CONSUMO#"):
            self.repositorio.delete(f"USER#{email}", str(consumo["sk"]))
        for feedback in self.repositorio.query_pk("FEEDBACK"):
            if str(feedback.get("email") or "") == email:
                feedback["email"] = ""
                self.repositorio.put(feedback)
        encerrar_sessoes(self.repositorio, email)
        encerrar_conexao(self.repositorio, email)
        if token:
            chave = digest(token)
            self.repositorio.delete(f"SESSION#{chave}", "SESSION")
            self.repositorio.delete(f"USER#{email}", f"SESSION#{chave}")
        self.repositorio.delete(f"USER#{email}", "PROFILE")

    @staticmethod
    def _encerrar_pagamento(cliente: str) -> None:
        from tjsp_cjsg.casos_de_uso.assinatura.apoio import pagamento

        try:
            pagamento().encerrar(cliente)
        except ValueError as exc:
            raise AuthError("Não foi possível encerrar o pagamento. A conta continua.", 502) from exc
