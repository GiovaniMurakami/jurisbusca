"""Frases que pedem algo à conversa e não trazem tema: repetir a busca e cumprimentar. O texto chega sem acento e em minúsculas."""

from __future__ import annotations

import re

_REPETE = re.compile(
    r"\b(?:quais foram os resultados|mostra os resultados|repete os resultados|"
    r"(?:repet(?:ir|e)|repita|refaz(?:er)?|refaca)\s+(?:a\s+|essa\s+|esta\s+|aquela\s+)?(?:mesma\s+)?(?:busca|consulta|pesquisa)|"
    r"(?:pesquis|busc|consult)\w*\s+(?:de\s+novo|novamente|outra\s+vez))\b"
)
_SO_REPETE = re.compile(
    r"^(?:por favor\s+)?(?:repet(?:ir|e)|repita|refaz(?:er)?|refaca|de novo|novamente|outra vez|mais uma vez)"
    r"(?:\s+por favor)?[\s.!?]*$"
)
_SAUDACAO = re.compile(
    r"^(?:oi+|ola+|opa|e ai|bom dia|boa tarde|boa noite|tudo bem|tudo bom)"
    r"(?:[\s,!.?]+(?:tudo bem|tudo bom|como vai))*[\s,!.?]*$"
)


def repete(dobrado: str) -> bool:
    """Pede a mesma consulta de novo. "Repetitivo", como em recurso repetitivo, continua sendo tema."""
    return bool(_REPETE.search(dobrado) or _SO_REPETE.match(dobrado.strip()))


def saudacao(dobrado: str) -> bool:
    """Um cumprimento sozinho. Ele não vira ementa."""
    return bool(_SAUDACAO.match(dobrado.strip()))
