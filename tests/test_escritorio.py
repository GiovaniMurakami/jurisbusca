import json

from tjsp_cjsg.billing import conceder_plano, set_pagamento
from tjsp_cjsg.chat import handler
from tjsp_cjsg.infra.ses.correio import memoria
from tjsp_cjsg.store import MemoryStore, get_store, set_store
from tests.apoio import pedir, token_do_cookie, token_do_email

FIM = "2099-01-01T00:00:00+00:00"
ORIGEM = "https://main.d34vbamn1fgnay.amplifyapp.com"


class _Stripe:
    def __init__(self) -> None:
        self.quantidades: list[int] = []
        self.quantidade = 3

    def checkout(self, *, email: str, plano, retorno: str, customer_id: str, quantidade: int = 1, cupom: str | None = None) -> str:
        self.quantidades.append(quantidade)
        return "https://checkout.stripe.com/c/pay/cs_escritorio"

    def _assinatura(self, subscription_id: str) -> dict:
        return {
            "id": subscription_id,
            "status": "active",
            "current_period_end": 4102444800,
            "customer": "cus_escritorio",
            "items": {"data": [{"id": "si_1", "quantity": self.quantidade}]},
        }

    def assinatura(self, subscription_id: str) -> dict:
        return self._assinatura(subscription_id)

    def alterar_quantidade(self, subscription_id: str, quantidade: int) -> dict:
        self.quantidade = quantidade
        return self._assinatura(subscription_id)

    def buscar(self, email: str) -> dict | None:
        return None

    def evento(self, payload: bytes, signature: str) -> dict:
        return json.loads(payload)

    def encerrar(self, customer_id: str) -> None:
        return None


def setup_function():
    set_store(MemoryStore())
    set_pagamento(_Stripe())


def teardown_function():
    set_pagamento(None)


def _conta(email: str) -> str:
    assert pedir("POST", "/signup", {"email": email, "password": "senha-forte", "aceite": True})["statusCode"] == 201
    return token_do_cookie(pedir("POST", "/confirmar", {"token": token_do_email()})["cookies"][0])


def _escritorio(email: str = "titular@example.com", usuarios: int = 3) -> str:
    token = _conta(email)
    conceder_plano(
        email,
        "escritorio",
        customer_id="cus_escritorio",
        subscription_id="sub_escritorio",
        periodo_fim=FIM,
        usuarios=usuarios,
    )
    return token


def _convidar(token: str, email: str) -> dict:
    return pedir("POST", "/escritorio/convites", {"email": email}, cookie=token)


def _membro(titular: str, email: str) -> str:
    assert _convidar(titular, email)["statusCode"] == 200
    convite = token_do_email()
    token = _conta(email)
    aceito = pedir("POST", "/escritorio/convite/aceitar", {"token": convite}, cookie=token)
    assert aceito["statusCode"] == 200, aceito["body"]
    return token


def _assinatura(token: str) -> dict:
    return json.loads(pedir("GET", "/me", cookie=token)["body"])["assinatura"]


def test_the_office_checkout_charges_each_user_and_keeps_the_minimum():
    token = _conta("titular@example.com")

    abaixo = pedir("POST", "/assinatura/checkout", {"plano": "escritorio", "usuarios": 2, "retorno": ORIGEM}, cookie=token)
    certo = pedir("POST", "/assinatura/checkout", {"plano": "escritorio", "usuarios": 5, "retorno": ORIGEM}, cookie=token)
    vendido = pedir("POST", "/assinatura/checkout", {"plano": "pro", "retorno": ORIGEM}, cookie=token)

    assert abaixo["statusCode"] == 400
    assert "de 3 a 50" in json.loads(abaixo["body"])["erro"]
    assert certo["statusCode"] == 200
    assert vendido["statusCode"] == 400


def test_the_webhook_records_the_users_and_sums_the_franchise():
    _conta("titular@example.com")
    evento = {
        "id": "evt_escritorio",
        "type": "checkout.session.completed",
        "data": {
            "object": {
                "mode": "subscription",
                "payment_status": "paid",
                "client_reference_id": "titular@example.com",
                "customer": "cus_escritorio",
                "subscription": "sub_escritorio",
                "metadata": {"plano": "escritorio", "email": "titular@example.com"},
            }
        },
    }

    resposta = handler(
        {
            "requestContext": {"http": {"method": "POST", "path": "/stripe/webhook"}},
            "headers": {"stripe-signature": "t=1,v1=x"},
            "body": json.dumps(evento),
        },
        None,
    )
    perfil = get_store().get("USER#titular@example.com", "PROFILE")

    assert resposta["statusCode"] == 200
    assert perfil["plano"] == "escritorio"
    assert perfil["usuarios"] == 3
    assert perfil["franquia"] == 1050


def test_a_member_uses_the_office_franchise_and_cannot_manage_it():
    titular = _escritorio()
    membro = _membro(titular, "membro@example.com")

    conversa = pedir("POST", "/conversations", cookie=membro)
    assinatura = _assinatura(membro)
    gerencia = pedir("POST", "/escritorio/convites", {"email": "outra@example.com"}, cookie=membro)
    painel = json.loads(pedir("GET", "/escritorio", cookie=titular)["body"])["escritorio"]

    assert conversa["statusCode"] == 201
    assert assinatura["nome"] == "Escritório"
    assert assinatura["gerenciavel"] is False
    assert assinatura["escritorio"] == {"papel": "membro", "titular": "titular@example.com", "usuarios": 3}
    assert gerencia["statusCode"] == 403
    assert [item["email"] for item in painel["membros"]] == ["membro@example.com"]
    assert painel["vagas"] == 1


def test_a_member_message_counts_on_the_holder():
    from tjsp_cjsg.billing import registrar_mensagem

    titular = _escritorio()
    _membro(titular, "membro@example.com")

    registrar_mensagem("membro@example.com")
    registrar_mensagem("membro@example.com")

    assert get_store().get("USER#titular@example.com", "PROFILE")["usadas"] == 2
    assert get_store().get("USER#membro@example.com", "PROFILE").get("usadas") is None


def test_the_office_stops_inviting_when_the_seats_are_taken():
    titular = _escritorio()

    primeiro = _convidar(titular, "um@example.com")
    segundo = _convidar(titular, "dois@example.com")
    terceiro = _convidar(titular, "tres@example.com")
    reenvio = _convidar(titular, "um@example.com")

    assert primeiro["statusCode"] == 200
    assert segundo["statusCode"] == 200
    assert terceiro["statusCode"] == 400
    assert "vagas" in json.loads(terceiro["body"])["erro"]
    assert reenvio["statusCode"] == 200
    assert memoria().mensagens[-1][1] == "Lembrete: convite para o JurisBusca"


def test_an_invite_only_opens_with_the_invited_email():
    titular = _escritorio()
    _convidar(titular, "membro@example.com")
    convite = token_do_email()
    intrusa = _conta("intrusa@example.com")

    recusado = pedir("POST", "/escritorio/convite/aceitar", {"token": convite}, cookie=intrusa)
    invalido = pedir("POST", "/escritorio/convite/aceitar", {"token": "inventado"}, cookie=intrusa)

    assert recusado["statusCode"] == 403
    assert "membro@example.com" in json.loads(recusado["body"])["erro"]
    assert invalido["statusCode"] == 400


def test_a_removed_member_goes_back_to_the_free_plan():
    titular = _escritorio()
    membro = _membro(titular, "membro@example.com")

    removido = pedir("DELETE", "/escritorio/membros", {"email": "membro@example.com"}, cookie=titular)
    depois = pedir("POST", "/conversations", cookie=membro)

    assert removido["statusCode"] == 200
    assert json.loads(removido["body"])["escritorio"]["membros"] == []
    assert depois["statusCode"] == 201
    assert _assinatura(membro)["id"] == "gratis"


def test_a_member_can_leave_the_office():
    titular = _escritorio()
    membro = _membro(titular, "membro@example.com")

    saiu = pedir("POST", "/escritorio/sair", cookie=membro)

    assert saiu["statusCode"] == 204
    assert _assinatura(membro)["id"] == "gratis"


def test_the_holder_changes_the_users_and_the_franchise_follows():
    titular = _escritorio()
    _membro(titular, "um@example.com")
    _convidar(titular, "dois@example.com")

    mais = pedir("POST", "/escritorio/usuarios", {"usuarios": 5}, cookie=titular)
    menos = pedir("POST", "/escritorio/usuarios", {"usuarios": 2}, cookie=titular)

    assert mais["statusCode"] == 200
    assert json.loads(mais["body"])["assinatura"]["mensagens"] == 1750
    assert json.loads(mais["body"])["escritorio"]["vagas"] == 2
    assert menos["statusCode"] == 400


def test_deleting_the_holder_account_releases_the_members():
    titular = _escritorio()
    membro = _membro(titular, "membro@example.com")

    apagada = pedir("DELETE", "/conta", {"password": "senha-forte"}, cookie=titular)

    assert apagada["statusCode"] == 204
    assert get_store().get("USER#membro@example.com", "PROFILE").get("escritorio") is None
    assert _assinatura(membro)["id"] == "gratis"


def test_the_entry_plan_has_the_ai_connection_but_no_petition(monkeypatch):
    monkeypatch.setattr("tjsp_cjsg.chat.perguntar", lambda *_args, **_kwargs: "achei o julgado")
    token = _conta("entrada@example.com")
    conceder_plano("entrada@example.com", "entrada", customer_id="cus", subscription_id="sub", periodo_fim=FIM)
    conversa = json.loads(pedir("POST", "/conversations", cookie=token)["body"])["id"]

    mcp = pedir("POST", "/", {"pergunta": "dano moral", "sessao": "s" * 36}, cookie=token)
    peticao = pedir(
        "POST",
        f"/conversations/{conversa}/messages",
        {"pergunta": "", "documento": "Petição sobre dano moral."},
        cookie=token,
    )
    assinatura = _assinatura(token)

    assert mcp["statusCode"] == 200
    assert json.loads(mcp["body"])["resposta"] == "achei o julgado"
    assert peticao["statusCode"] == 402
    assert "petição" in json.loads(peticao["body"])["erro"]
    assert assinatura["mcp"] is True and assinatura["peticao"] is False


def test_the_free_plan_has_no_ai_connection(monkeypatch):
    monkeypatch.setattr("tjsp_cjsg.chat.perguntar", lambda *_args, **_kwargs: "o modelo não deveria entrar")
    token = _conta("gratis@example.com")

    mcp = pedir("POST", "/", {"pergunta": "dano moral", "sessao": "s" * 36}, cookie=token)

    assert mcp["statusCode"] == 402
    erro = json.loads(mcp["body"])["erro"]
    assert "conexão com uma IA" in erro and "O Entrada, o Profissional e o Escritório incluem." in erro
    assert _assinatura(token)["mcp"] is False
