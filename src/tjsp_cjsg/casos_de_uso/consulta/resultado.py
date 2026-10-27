"""O retorno da ferramenta no stream do harness: filtros, total e decisões, mesmo com o JSON cortado."""

from __future__ import annotations

import json
import re


def ultimos_filtros(tool_blocks: dict[int, list[str]], tool_json: list[object]) -> dict:
    found: dict = {}
    for index in sorted(tool_blocks):
        batch = _achar_filtros("".join(tool_blocks[index]))
        if batch:
            found = batch
    for payload in tool_json:
        batch = _achar_filtros(payload)
        if batch:
            found = batch
    return found


def _achar_filtros(value: object) -> dict:
    found: dict = {}

    def visitar(item: object) -> None:
        nonlocal found
        if isinstance(item, dict):
            filtros = item.get("filtros")
            if isinstance(filtros, dict) and filtros:
                found = filtros
            for child in item.values():
                visitar(child)
            return
        if isinstance(item, list):
            for child in item:
                visitar(child)
            return
        if isinstance(item, str):
            text = item.strip()
            if text.startswith("{") or text.startswith("["):
                try:
                    parsed = json.loads(text)
                except json.JSONDecodeError:
                    return
                visitar(parsed)

    visitar(value)
    return found


def ultima_consulta(tool_blocks: dict[int, list[str]], tool_json: list[object]) -> dict:
    bruto: dict = {}
    for index in sorted(tool_blocks):
        achado = _achar_consulta("".join(tool_blocks[index]))
        if achado:
            bruto = achado
    for payload in tool_json:
        achado = _achar_consulta(payload)
        if achado:
            bruto = achado
    decisoes = ultimas_decisoes(tool_blocks, tool_json)
    lista = bruto.get("decisoes")
    total = bruto.get("total")
    return {
        "decisoes": decisoes,
        "total": total if isinstance(total, int) else None,
        "mostradas": len(lista) if isinstance(lista, list) else len(decisoes),
        "filtros": bruto.get("filtros") if isinstance(bruto.get("filtros"), dict) else {},
        "busca_ampla": bool(bruto.get("busca_ampla")),
    }


def _achar_consulta(value: object) -> dict:
    found: dict = {}

    def visitar(item: object) -> None:
        nonlocal found
        if isinstance(item, dict):
            if isinstance(item.get("decisoes"), list) and "total" in item:
                found = item
            for child in item.values():
                visitar(child)
            return
        if isinstance(item, list):
            for child in item:
                visitar(child)
            return
        if isinstance(item, str):
            text = item.strip()
            parsed = _ler_json(text)
            if parsed is None:
                recuperado = _recuperar_consulta(text)
                if recuperado:
                    found = recuperado
                return
            visitar(parsed)

    visitar(value)
    return found


def ultimas_decisoes(tool_blocks: dict[int, list[str]], tool_json: list[object]) -> list[dict]:
    found: list[dict] = []
    for index in sorted(tool_blocks):
        batch: list[dict] = []
        _coletar("".join(tool_blocks[index]), batch)
        if batch:
            found = batch
    for payload in tool_json:
        batch = []
        _coletar(payload, batch)
        if batch:
            found = batch
    return found


def _coletar(value: object, found: list[dict]) -> None:
    if isinstance(value, dict):
        decisoes = value.get("decisoes")
        if isinstance(decisoes, list):
            found.extend(item for item in decisoes if isinstance(item, dict) and item.get("ementa"))
        for child in value.values():
            _coletar(child, found)
        return
    if isinstance(value, list):
        for child in value:
            _coletar(child, found)
        return
    if isinstance(value, str):
        text = value.strip()
        parsed = _ler_json(text)
        if parsed is None:
            found.extend(item for item in _objetos_de_decisao(text) if item.get("ementa"))
            return
        _coletar(parsed, found)


def _ler_json(text: str) -> object | None:
    if not text.startswith("{") and not text.startswith("["):
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def _recuperar_consulta(text: str) -> dict:
    """Lê total, filtros e decisões de um JSON cortado no meio."""
    decisoes = [item for item in _objetos_de_decisao(text) if item.get("ementa")]
    total = re.search(r'"total"\s*:\s*(\d+)', text)
    if not decisoes and not total:
        return {}
    filtros: dict = {}
    marca = text.find('"filtros"')
    if marca >= 0:
        abre = text.find("{", marca)
        if abre >= 0:
            try:
                lido, _fim = json.JSONDecoder().raw_decode(text, abre)
            except json.JSONDecodeError:
                lido = {}
            if isinstance(lido, dict):
                filtros = lido
    consulta = {
        "decisoes": decisoes,
        "busca_ampla": bool(re.search(r'"busca_ampla"\s*:\s*true', text)),
        "filtros": filtros,
    }
    if total:
        consulta["total"] = int(total.group(1))
    return consulta


def _objetos_de_decisao(text: str) -> list[dict]:
    marca = text.find('"decisoes"')
    if marca < 0:
        return []
    abre = text.find("[", marca)
    if abre < 0:
        return []
    decoder = json.JSONDecoder()
    indice = abre + 1
    limite = len(text)
    achados: list[dict] = []
    while indice < limite:
        while indice < limite and text[indice] in " \n\r\t,":
            indice += 1
        if indice >= limite or text[indice] != "{":
            break
        try:
            objeto, fim = decoder.raw_decode(text, indice)
        except json.JSONDecodeError:
            break
        if isinstance(objeto, dict):
            achados.append(objeto)
        indice = fim
    return achados
