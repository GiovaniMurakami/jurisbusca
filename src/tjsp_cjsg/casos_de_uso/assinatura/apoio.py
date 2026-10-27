"""Perfil da assinatura. O Stripe entra pela composição."""

from datetime import datetime, timezone

from tjsp_cjsg.casos_de_uso.apoio import tabela
from tjsp_cjsg.dominio.entidade.plano import PLANOS, Plano, franquia_de
from tjsp_cjsg.dominio.gateway.repositorio import Store
from tjsp_cjsg.helpers.seguranca import ORIGENS


def pagamento():
    from tjsp_cjsg.composicao.servicos import pagamento as obter_pagamento

    return obter_pagamento()


def profile(table: Store, email: str) -> dict | None:
    return table.get(f"USER#{email}", "PROFILE")


def publicado(plano_id: str) -> bool:
    plano = PLANOS.get(plano_id)
    return plano is not None and plano.publicado


def concedido(profile_item: dict) -> bool:
    """Plano gravado direto no perfil. O Stripe não substitui nem apaga. O grátis cede ao plano pago."""
    plano = PLANOS.get(str(profile_item.get("plano") or ""))
    return plano is not None and not plano.publicado and not plano.gratuito


def vigente(profile_item: dict) -> bool:
    if not profile_item.get("plano") or not profile_item.get("periodoFim"):
        return False
    try:
        fim = datetime.fromisoformat(str(profile_item["periodoFim"]))
    except ValueError:
        return False
    if fim.tzinfo is None:
        fim = fim.replace(tzinfo=timezone.utc)
    return fim > datetime.now(timezone.utc)


def franquia(plano: Plano, usuarios: int = 1) -> int | str:
    return franquia_de(plano, usuarios)


def usuarios_da_assinatura(sub: dict) -> int:
    """A quantidade do item da assinatura: no plano por usuário, quantas pessoas o escritório paga."""
    items = sub.get("items") if isinstance(sub.get("items"), dict) else {}
    data = items.get("data") if isinstance(items.get("data"), list) else []
    if data and isinstance(data[0], dict):
        try:
            return max(int(data[0].get("quantity") or 1), 1)
        except (TypeError, ValueError):
            return 1
    return 1


def retorno(valor: str) -> str:
    origem = valor.strip().rstrip("/")
    if origem not in ORIGENS:
        raise ValueError("Não reconheci o endereço de retorno.")
    return origem


def reais(centavos: int) -> str:
    inteiro, cents = divmod(centavos, 100)
    return f"R$ {inteiro},{cents:02d}"


def periodo(sub: dict) -> str:
    end = sub.get("current_period_end")
    if not end:
        items = sub.get("items") if isinstance(sub.get("items"), dict) else {}
        data = items.get("data") if isinstance(items.get("data"), list) else []
        if data and isinstance(data[0], dict):
            end = data[0].get("current_period_end")
    if not end:
        raise ValueError("A assinatura do Stripe não trouxe o fim do período.")
    return datetime.fromtimestamp(int(end), timezone.utc).isoformat(timespec="seconds")


def repositorio(store: Store | None) -> Store:
    return tabela(store)
