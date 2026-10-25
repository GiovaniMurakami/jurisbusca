import json

from tjsp_cjsg.casos_de_uso.apoio import epoca
from tjsp_cjsg.chat import handler
from tjsp_cjsg.dominio.erros import AuthError
from tjsp_cjsg.infra.ses.correio import SesCorreio, definir, memoria
from tjsp_cjsg.store import MemoryStore, get_store, set_store


def setup_function():
    set_store(MemoryStore())
    memoria().limpar()
    definir(None)


def test_signup_sends_a_confirmation_and_login_waits_for_it():
    criado = _request("POST", "/signup", {"email": "ana@example.com", "password": "senha-forte", "aceite": True})
    bloqueado = _request("POST", "/login", {"email": "ana@example.com", "password": "senha-forte"})
    confirmado = _request("POST", "/confirmar", {"token": memoria().ultimo_token()})
    de_novo = _request("POST", "/confirmar", {"token": memoria().ultimo_token()})

    assert criado["statusCode"] == 201
    assert "cookies" not in criado
    assert memoria().mensagens[-1][0] == "ana@example.com"
    assert "/confirmar?token=" in memoria().mensagens[-1][2]
    assert "Confirmar e-mail" in memoria().mensagens[-1][3]
    assert memoria().ultimo_token() in memoria().mensagens[-1][3]
    assert bloqueado["statusCode"] == 403
    assert confirmado["statusCode"] == 200
    assert confirmado["cookies"][0].startswith("tjsp_sessao=")
    assert de_novo["statusCode"] == 400
    assert _request("POST", "/login", {"email": "ana@example.com", "password": "senha-forte"})["statusCode"] == 200


def test_an_old_account_without_the_flag_still_enters():
    _request("POST", "/signup", {"email": "velha@example.com", "password": "senha-forte", "aceite": True})
    _request("POST", "/confirmar", {"token": memoria().ultimo_token()})
    perfil = get_store().get("USER#velha@example.com", "PROFILE")
    perfil.pop("emailVerificado")
    get_store().put(perfil)

    assert _request("POST", "/login", {"email": "velha@example.com", "password": "senha-forte"})["statusCode"] == 200


def test_resend_and_unknown_address_keep_the_same_answer():
    _request("POST", "/signup", {"email": "ana@example.com", "password": "senha-forte", "aceite": True})
    antes = len(memoria().mensagens)
    conhecido = _request("POST", "/email/reenviar", {"email": "ana@example.com"})
    sumido = _request("POST", "/email/reenviar", {"email": "ninguem@example.com"})

    assert conhecido["statusCode"] == 200
    assert sumido["statusCode"] == 200
    assert json.loads(conhecido["body"]) == json.loads(sumido["body"])
    assert len(memoria().mensagens) == antes + 1


def test_forgot_password_replaces_the_password_and_closes_old_sessions():
    _request("POST", "/signup", {"email": "ana@example.com", "password": "senha-forte", "aceite": True})
    primeira = _token(_request("POST", "/confirmar", {"token": memoria().ultimo_token()})["cookies"][0])
    sumido = _request("POST", "/senha/esqueci", {"email": "ninguem@example.com"})
    antes = len(memoria().mensagens)
    pedido = _request("POST", "/senha/esqueci", {"email": "ana@example.com"})
    nova = _request(
        "POST",
        "/senha/redefinir",
        {"token": memoria().ultimo_token(), "password": "senha-nova-123"},
    )

    assert sumido["statusCode"] == 200
    assert pedido["statusCode"] == 200
    assert json.loads(sumido["body"]) == json.loads(pedido["body"])
    assert len(memoria().mensagens) == antes + 1
    assert "/redefinir?token=" in memoria().mensagens[-1][2]
    assert "Escolher nova senha" in memoria().mensagens[-1][3]
    assert nova["statusCode"] == 200
    assert _request("GET", "/me", cookie=primeira)["statusCode"] == 401
    assert _request("POST", "/login", {"email": "ana@example.com", "password": "senha-forte"})["statusCode"] == 401
    assert _request("POST", "/login", {"email": "ana@example.com", "password": "senha-nova-123"})["statusCode"] == 200
    assert _request("POST", "/senha/redefinir", {"token": memoria().ultimo_token(), "password": "senha-nova-123"})["statusCode"] == 400


def test_an_expired_link_is_refused():
    _request("POST", "/signup", {"email": "ana@example.com", "password": "senha-forte", "aceite": True})
    token = memoria().ultimo_token()
    from tjsp_cjsg.casos_de_uso.conta.apoio import digest

    item = get_store().get(f"LINK#{digest(token)}", "confirmacao")
    item["ttl"] = epoca() - 10
    get_store().put(item)

    assert _request("POST", "/confirmar", {"token": token})["statusCode"] == 400


def test_a_failed_email_removes_the_new_account():
    class _Falha:
        def enviar(self, destino: str, assunto: str, texto: str, html: str = "") -> None:
            del destino, assunto, texto, html
            raise AuthError("Não foi possível enviar o e-mail.", 502)

    definir(_Falha())
    resposta = _request("POST", "/signup", {"email": "ana@example.com", "password": "senha-forte", "aceite": True})

    assert resposta["statusCode"] == 502
    assert get_store().get("USER#ana@example.com", "PROFILE") is None


def test_ses_maps_a_client_failure():
    class _Cliente:
        def __init__(self) -> None:
            self.pedido = None

        def send_email(self, **kwargs):
            self.pedido = kwargs
            if kwargs["Destination"]["ToAddresses"] == ["falha@example.com"]:
                raise RuntimeError("ses")

    cliente = _Cliente()
    correio = SesCorreio(cliente, origem="JurisBusca <noreply@jurisbusca.com.br>")
    correio.enviar("ana@example.com", "Confirme", "texto", "<p>Confirme</p>")

    assert cliente.pedido["FromEmailAddress"] == "JurisBusca <noreply@jurisbusca.com.br>"
    assert cliente.pedido["Destination"]["ToAddresses"] == ["ana@example.com"]
    assert cliente.pedido["Content"]["Simple"]["Body"]["Html"]["Data"] == "<p>Confirme</p>"
    try:
        correio.enviar("falha@example.com", "Confirme", "texto")
    except AuthError as exc:
        assert exc.status == 502
    else:
        raise AssertionError("o envio falho deveria recusar")


def _request(method: str, path: str, body: dict | None = None, cookie: str = "") -> dict:
    event = {
        "requestContext": {"http": {"method": method, "path": path}},
        "headers": {"cookie": f"tjsp_sessao={cookie}"} if cookie else {},
        "body": "" if body is None else json.dumps(body),
    }
    return handler(event, None)


def _token(cookie: str) -> str:
    return cookie.split(";", 1)[0].split("=", 1)[1]
