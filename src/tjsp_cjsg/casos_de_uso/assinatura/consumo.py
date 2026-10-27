"""O consumo do período, no item de quem paga: mensagens por dia, por pessoa e por origem."""

from datetime import date, datetime, timedelta, timezone

from tjsp_cjsg.dominio.gateway.repositorio import Store

BRASILIA = timezone(timedelta(hours=-3))
ORIGENS = ("pagina", "ia")
GUARDA = 120 * 24 * 60 * 60


def chave(perfil: dict) -> str:
    """Um item por período: a renovação começa outro, e o anterior expira sozinho."""
    return f"CONSUMO#{perfil.get('periodoFim') or ''}"


def hoje() -> date:
    return datetime.now(BRASILIA).date()


def fim_do_periodo(perfil: dict) -> datetime | None:
    try:
        fim = datetime.fromisoformat(str(perfil.get("periodoFim") or ""))
    except ValueError:
        return None
    return fim if fim.tzinfo else fim.replace(tzinfo=timezone.utc)


def inicio_do_periodo(fim: datetime) -> date:
    """O perfil guarda só o fim; o período é o mês que termina nele."""
    ano, mes = (fim.year, fim.month - 1) if fim.month > 1 else (fim.year - 1, 12)
    dia = min(fim.day, _dias_do_mes(ano, mes))
    return fim.replace(year=ano, month=mes, day=dia).astimezone(BRASILIA).date()


def _dias_do_mes(ano: int, mes: int) -> int:
    seguinte = date(ano + 1, 1, 1) if mes == 12 else date(ano, mes + 1, 1)
    return (seguinte - timedelta(days=1)).day


def _somar(mapa: dict, chave_do_mapa: str) -> None:
    mapa[chave_do_mapa] = int(mapa.get(chave_do_mapa) or 0) + 1


def registrar_consumo(table: Store, dono: str, email: str, perfil: dict, origem: str) -> None:
    item = table.get(f"USER#{dono}", chave(perfil)) or {"pk": f"USER#{dono}", "sk": chave(perfil)}
    for campo in ("dias", "pessoas", "origens"):
        item[campo] = dict(item.get(campo) or {})
    _somar(item["dias"], hoje().isoformat())
    _somar(item["pessoas"], email)
    _somar(item["origens"], origem if origem in ORIGENS else "pagina")
    fim = fim_do_periodo(perfil)
    if fim is not None:
        item["ttl"] = int(fim.timestamp()) + GUARDA
    table.put(item)
