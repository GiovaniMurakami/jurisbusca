"""O titular convida uma pessoa por e-mail. O convite ocupa uma vaga por 7 dias."""

import secrets

from tjsp_cjsg.casos_de_uso.apoio import agora, epoca
from tjsp_cjsg.casos_de_uso.conta.apoio import digest, email_valido
from tjsp_cjsg.casos_de_uso.conta.mensagem import html_convite, pagina, texto_convite
from tjsp_cjsg.casos_de_uso.escritorio.apoio import (
    PRAZO_DO_CONVITE,
    ocupados,
    perfil_do_titular,
    tirar_convite,
)
from tjsp_cjsg.dominio.gateway.correio import Correio
from tjsp_cjsg.dominio.gateway.repositorio import Store


class ConvidarMembro:
    def __init__(self, repositorio: Store, correio: Correio) -> None:
        self.repositorio = repositorio
        self.correio = correio

    @staticmethod
    def criar(repositorio: Store, correio: Correio | None = None) -> "ConvidarMembro":
        from tjsp_cjsg.infra.ses.correio import obter

        return ConvidarMembro(repositorio, correio or obter())

    def executar(self, titular: str, email: str) -> None:
        perfil = perfil_do_titular(self.repositorio, titular)
        convidado = email_valido(email)
        if convidado == titular:
            raise ValueError("Você já faz parte do escritório.")
        if self.repositorio.get(f"USER#{titular}", f"MEMBRO#{convidado}") is not None:
            raise ValueError("Essa pessoa já faz parte do escritório.")
        reenvio = self.repositorio.get(f"USER#{titular}", f"CONVITE#{convidado}") is not None
        tirar_convite(self.repositorio, titular, convidado)
        usuarios = int(perfil.get("usuarios") or 1)
        if ocupados(self.repositorio, titular) >= usuarios:
            raise ValueError(f"As {usuarios} vagas do escritório estão ocupadas. Aumente os usuários para convidar.")
        token = secrets.token_urlsafe(32)
        chave = digest(token)
        expira = epoca() + PRAZO_DO_CONVITE
        self.repositorio.put({"pk": f"CONVITE#{chave}", "sk": "CONVITE", "titular": titular, "email": convidado, "ttl": expira})
        self.repositorio.put(
            {
                "pk": f"USER#{titular}",
                "sk": f"CONVITE#{convidado}",
                "email": convidado,
                "chave": chave,
                "enviado": agora(),
                "ttl": expira,
            }
        )
        link = pagina("/convite", token)
        assunto = "Lembrete: convite para o JurisBusca" if reenvio else "Convite para o JurisBusca"
        self.correio.enviar(convidado, assunto, texto_convite(titular, link), html_convite(titular, link))
