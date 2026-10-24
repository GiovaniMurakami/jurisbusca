"""Cookie HttpOnly da sessão."""

COOKIE_NAME = "tjsp_sessao"


def cookie_header(token: str, *, secure: bool) -> str:
    flags = "HttpOnly; SameSite=Lax; Path=/; Max-Age=1209600"
    if secure:
        flags += "; Secure"
    return f"{COOKIE_NAME}={token}; {flags}"


def clear_cookie(*, secure: bool) -> str:
    flags = "HttpOnly; SameSite=Lax; Path=/; Max-Age=0"
    if secure:
        flags += "; Secure"
    return f"{COOKIE_NAME}=; {flags}"


def read_cookie(event: dict, name: str = COOKIE_NAME) -> str:
    header = (event.get("headers") or {}).get("cookie", "")
    pieces = [header]
    for cookie in event.get("cookies") or []:
        pieces.append(str(cookie))
    prefix = f"{name}="
    for piece in ";".join(pieces).split(";"):
        item = piece.strip()
        if item.startswith(prefix):
            return item[len(prefix) :]
    return ""
