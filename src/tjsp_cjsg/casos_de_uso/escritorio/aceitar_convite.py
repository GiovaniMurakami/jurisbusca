"""A pessoa convidada entra no escritório com a conta do e-mail convidado."""

from tjsp_cjsg.casos_de_uso.apoio import agora, epoca
from tjsp_cjsg.casos_de_uso.assinatura.apoio import profile
from tjsp_cjsg.casos_de_uso.conta.apoio import digest
from tjsp_cjsg.casos_de_uso.escritorio.apoio import perfil_do_titular, tirar_convite, tirar_membro
from tjsp_cjsg.dominio.erros import AuthError
from tjsp_cjsg.dominio.gateway.repositorio import Store

_INVALIDO = "Este convite não vale mais. Peça outro a quem convidou."


class AceitarConvite:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "AceitarConvite":
        return AceitarConvite(repositorio)

    def executar(self, email: str, token: str) -> dict:
        bruto = token.strip()
        if not bruto or len(bruto) > 200:
            raise AuthError(_INVALIDO)
        convite = self.repositorio.get(f"CONVITE#{digest(bruto)}", "CONVITE")
        if convite is None or int(convite.get("ttl") or 0) <= epoca():
            raise AuthError(_INVALIDO)
        if str(convite["email"]) != email:
            raise AuthError(f"Este convite é para {convite['email']}. Entre com esse e-mail para aceitar.", 403)
        titular = str(convite["titular"])
        perfil_do_titular(self.repositorio, titular)
        perfil = profile(self.repositorio, email)
        if perfil is None:
            raise AuthError("Entre para continuar.", 401)
        anterior = str(perfil.get("escritorio") or "")
        if anterior and anterior != titular:
            tirar_membro(self.repositorio, anterior, email)
            perfil = profile(self.repositorio, email) or perfil
        self.repositorio.put({"pk": f"USER#{titular}", "sk": f"MEMBRO#{email}", "email": email, "desde": agora()})
        perfil["escritorio"] = titular
        self.repositorio.put(perfil)
        tirar_convite(self.repositorio, titular, email)
        return {"titular": titular}
