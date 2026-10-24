"""Lê um ano, uma semana ou um termo dito em frase e devolve os filtros da busca."""

from __future__ import annotations

import calendar
import re
from datetime import date, timedelta

_ACENTOS = str.maketrans(
    "áàâãäéèêëíìîïóòôõöúùûüç",
    "aaaaaeeeeiiiiooooouuuuc",
)
_PROCESSO = re.compile(r"\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}")
_REPETE = re.compile(
    r"\b(?:quais foram os resultados|mostra os resultados|repete a busca|"
    r"repetir a busca|repete os resultados)\b"
)
_TERMO = re.compile(
    r"\b(?:o termo|os termos|a palavra|as palavras|a expressao)\s+"
    r"(?:(?:seria|seriam|sao|eh|e)\s+|:\s*)?"
    r"(.+?)(?=\s+e\s+(?:o|a)\s+(?:filtro|data|periodo)|\s*$)"
)
_SOLTAS = {
    "a", "ano", "ao", "aos", "apenas", "as", "assim", "busca", "buscar", "busque",
    "com", "consulta", "consultar", "da", "das", "de", "decisao", "decisoes",
    "devolva", "diz", "dizer", "do", "dos", "e", "eh", "em", "entao", "entre",
    "eu", "expressao", "favor", "filtro", "filtros", "foram", "hoje", "julgado",
    "julgados", "julgamento", "manter", "mantendo", "me", "mesma", "mesmo",
    "na", "nao", "nas", "no", "nos", "o", "ok", "okay", "os", "palavra",
    "palavras", "para", "periodo", "por", "porfavor", "pesquisa", "pesquise",
    "quais", "que", "quero", "recorte", "resultado", "resultados", "se",
    "seria", "seriam", "so", "sobre", "tambem", "termo", "termos", "um", "uma",
}

_MESES = {
    "janeiro": 1,
    "fevereiro": 2,
    "marco": 3,
    "abril": 4,
    "maio": 5,
    "junho": 6,
    "julho": 7,
    "agosto": 8,
    "setembro": 9,
    "outubro": 10,
    "novembro": 11,
    "dezembro": 12,
}
_MES = "|".join(_MESES)


def ementa_no_fio(frases: list[str], hoje: date) -> str:
    """A última ementa que a pessoa nomeou no fio, mesmo que a busca seguinte tenha trocado o termo."""
    ementa = ""
    for frase in frases:
        dito = tema_dito(frase, hoje)
        if dito:
            ementa = dito
    return ementa


def tema_dito(texto: str, hoje: date) -> str:
    """O tema desta frase. Vazio quando ela só muda a data."""
    original = " ".join(texto.split())
    if not original or _PROCESSO.fullmatch(original):
        return ""
    dobrado = _dobrar(original)
    if _REPETE.search(dobrado):
        return ""
    periodos = _periodos(dobrado, hoje)
    termo = _termo_explicito(dobrado)
    return _tema(original, periodos, termo)


def entender(texto: str, filtros: dict[str, str] | None, hoje: date) -> dict[str, str] | None:
    """Devolve os filtros quando a frase diz o período ou o termo. Senão, None."""
    original = " ".join(texto.split())
    if not original:
        return None
    if _PROCESSO.fullmatch(original):
        return _pedido(processo=original)
    anterior = filtros or {}
    alinhado = _PROCESSO.sub(lambda item: " " * len(item.group()), original)
    dobrado = _dobrar(alinhado)
    periodos = _periodos(dobrado, hoje)
    termo = _termo_explicito(dobrado)
    if _REPETE.search(dobrado) and not periodos and not termo and anterior.get("ementa"):
        return _pedido(
            ementa=anterior.get("ementa", ""),
            inicio=anterior.get("inicio", ""),
            fim=anterior.get("fim", ""),
            classe=anterior.get("classe", ""),
            livre=anterior.get("livre", ""),
            processo=anterior.get("processo", ""),
        )
    if not any(item[3] for item in periodos) and not termo:
        return None
    tema = _tema(alinhado, periodos, termo)
    inicio, fim = _escolher(periodos)
    ementa = tema or _tirar_ano(anterior.get("ementa", ""), inicio, fim)
    if not ementa and not anterior.get("livre") and not anterior.get("processo"):
        return None
    if not periodos:
        inicio = anterior.get("inicio", "")
        fim = anterior.get("fim", "")
    if tema:
        return _pedido(ementa=ementa, inicio=inicio, fim=fim, tema=tema)
    return _pedido(
        ementa=ementa,
        inicio=inicio,
        fim=fim,
        classe=anterior.get("classe", ""),
        livre=anterior.get("livre", ""),
        processo=anterior.get("processo", ""),
        tema=tema,
    )


def _pedido(
    ementa: str = "",
    inicio: str = "",
    fim: str = "",
    classe: str = "",
    livre: str = "",
    processo: str = "",
    tema: str = "",
) -> dict[str, str]:
    return {
        "ementa": ementa,
        "inicio": inicio,
        "fim": fim,
        "classe": classe,
        "livre": livre,
        "processo": processo,
        "tema": tema,
    }


def _dobrar(texto: str) -> str:
    return texto.lower().translate(_ACENTOS)


def _termo_explicito(dobrado: str) -> tuple[int, int] | None:
    achado = _TERMO.search(dobrado)
    if not achado:
        return None
    return achado.start(1), achado.end(1)


def _tirar_ano(ementa: str, inicio: str, fim: str) -> str:
    if len(inicio) != 10 or inicio[6:] != fim[6:]:
        return ementa
    return " ".join(palavra for palavra in ementa.split() if palavra != inicio[6:])


def _tema(alinhado: str, periodos: list[tuple[int, int, int, str, str]], termo: tuple[int, int] | None) -> str:
    sem_periodo = _sem_trechos(
        alinhado,
        [(comeco, fim) for _prioridade, comeco, fim, _inicio, _data in periodos],
    )
    bruto = sem_periodo[termo[0] : termo[1]] if termo else sem_periodo
    palavras = []
    for palavra in bruto.split():
        limpa = palavra.strip(".,;:!?()[]\"'")
        if not limpa or _dobrar(limpa) in _SOLTAS:
            continue
        palavras.append(limpa)
    return " ".join(palavras)


def _sem_trechos(texto: str, trechos: list[tuple[int, int]]) -> str:
    caracteres = list(texto)
    for inicio, fim in trechos:
        for indice in range(max(0, inicio), min(len(texto), fim)):
            caracteres[indice] = " "
    return "".join(caracteres)


def _periodos(dobrado: str, hoje: date) -> list[tuple[int, int, int, str, str]]:
    achados: list[tuple[int, int, int, str, str]] = []
    for prioridade, expressao, ler in _EXPRESSOES:
        for achado in expressao.finditer(dobrado):
            lido = ler(achado, hoje)
            inicio, fim = lido if lido is not None else ("", "")
            achados.append((prioridade, achado.start(), achado.end(), inicio, fim))
    escolhidos: list[tuple[int, int, int, str, str]] = []
    ocupados: list[tuple[int, int]] = []
    ordem = sorted(achados, key=lambda item: (-item[0], -(item[2] - item[1])))
    for prioridade, comeco, fim_texto, inicio, fim in ordem:
        if any(not (fim_texto <= ocupado[0] or comeco >= ocupado[1]) for ocupado in ocupados):
            continue
        ocupados.append((comeco, fim_texto))
        escolhidos.append((prioridade, comeco, fim_texto, inicio, fim))
    return escolhidos


def _escolher(periodos: list[tuple[int, int, int, str, str]]) -> tuple[str, str]:
    validos = [item for item in periodos if item[3]]
    if not validos:
        return "", ""
    _prioridade, _comeco, _fim, inicio, fim = max(validos, key=lambda item: (item[0], item[2] - item[1]))
    return inicio, fim


def _data(valor: date) -> str:
    return valor.strftime("%d/%m/%Y")


def _limite(inicio: date, fim: date, hoje: date) -> tuple[str, str] | None:
    if fim > hoje:
        fim = hoje
    if inicio > fim or inicio > hoje:
        return None
    return _data(inicio), _data(fim)


def _ano(numero: str, hoje: date) -> tuple[date, date] | None:
    ano = int(numero)
    if ano < 1990 or ano > hoje.year:
        return None
    return date(ano, 1, 1), date(ano, 12, 31)


def _intervalo_datas(achado: re.Match[str], hoje: date) -> tuple[str, str] | None:
    try:
        inicio = date.fromisoformat(_iso(achado.group(1)))
        fim = date.fromisoformat(_iso(achado.group(2)))
    except ValueError:
        return None
    if inicio > fim:
        inicio, fim = fim, inicio
    return _limite(inicio, fim, hoje)


def _iso(valor: str) -> str:
    dia, mes, ano = valor.split("/")
    return f"{ano}-{mes}-{dia}"


def _intervalo_anos(achado: re.Match[str], hoje: date) -> tuple[str, str] | None:
    primeiro = _ano(achado.group(1), hoje)
    segundo = _ano(achado.group(2), hoje)
    if primeiro is None or segundo is None:
        return None
    inicio = min(primeiro[0], segundo[0])
    fim = max(primeiro[1], segundo[1])
    return _limite(inicio, fim, hoje)


def _semestre(achado: re.Match[str], hoje: date) -> tuple[str, str] | None:
    base = _ano(achado.group(2), hoje)
    if base is None:
        return None
    ano = base[0].year
    if achado.group(1) == "primeiro":
        return _limite(date(ano, 1, 1), date(ano, 6, 30), hoje)
    return _limite(date(ano, 7, 1), date(ano, 12, 31), hoje)


def _meses(achado: re.Match[str], hoje: date) -> tuple[str, str] | None:
    base = _ano(achado.group(3), hoje)
    if base is None:
        return None
    ano = base[0].year
    primeiro = _MESES[achado.group(1)]
    segundo = _MESES[achado.group(2)]
    if primeiro > segundo:
        primeiro, segundo = segundo, primeiro
    ultimo = calendar.monthrange(ano, segundo)[1]
    return _limite(date(ano, primeiro, 1), date(ano, segundo, ultimo), hoje)


_DIA_TOKEN = (
    "trinta e um|vinte e nove|vinte e oito|vinte e sete|vinte e seis|vinte e cinco|"
    "vinte e quatro|vinte e tres|vinte e dois|vinte e um|trinta|vinte|"
    "dezenove|dezoito|dezessete|dezesseis|quinze|quatorze|catorze|treze|doze|onze|"
    "primeiro|segundo|terceiro|quarto|quinto|sexto|setimo|oitavo|nono|decimo|"
    "nove|oito|sete|seis|cinco|quatro|tres|dois|um|dez"
)
_DIA_NUMERO = {
    "primeiro": 1,
    "um": 1,
    "segundo": 2,
    "dois": 2,
    "terceiro": 3,
    "tres": 3,
    "quarto": 4,
    "quatro": 4,
    "quinto": 5,
    "cinco": 5,
    "sexto": 6,
    "seis": 6,
    "setimo": 7,
    "sete": 7,
    "oitavo": 8,
    "oito": 8,
    "nono": 9,
    "nove": 9,
    "decimo": 10,
    "dez": 10,
    "onze": 11,
    "doze": 12,
    "treze": 13,
    "quatorze": 14,
    "catorze": 14,
    "quinze": 15,
    "dezesseis": 16,
    "dezessete": 17,
    "dezoito": 18,
    "dezenove": 19,
    "vinte": 20,
    "trinta": 30,
}
_DEPOIS_DE_VINTE = {
    "um": 1,
    "dois": 2,
    "tres": 3,
    "quatro": 4,
    "cinco": 5,
    "seis": 6,
    "sete": 7,
    "oito": 8,
    "nove": 9,
}


def _dia(achado: re.Match[str], hoje: date) -> tuple[str, str] | None:
    numero = _numero_do_dia(achado.group(1))
    mes = _MESES.get(achado.group(2))
    if numero is None or mes is None:
        return None
    ano = int(achado.group(3)) if achado.group(3) else hoje.year
    if ano < 1990 or ano > hoje.year:
        return None
    try:
        alvo = date(ano, mes, numero)
    except ValueError:
        return None
    if not achado.group(3) and alvo > hoje:
        alvo = date(ano - 1, mes, numero)
    return _limite(alvo, alvo, hoje)


def _numero_do_dia(token: str) -> int | None:
    if token.isdigit():
        dia = int(token)
        return dia if 1 <= dia <= 31 else None
    if token in _DIA_NUMERO:
        return _DIA_NUMERO[token]
    if token.startswith("vinte e "):
        unidade = _DEPOIS_DE_VINTE.get(token.removeprefix("vinte e "))
        return 20 + unidade if unidade else None
    if token == "trinta e um":
        return 31
    return None


def _mes(achado: re.Match[str], hoje: date) -> tuple[str, str] | None:
    base = _ano(achado.group(2), hoje)
    if base is None:
        return None
    ano = base[0].year
    mes = _MESES[achado.group(1)]
    ultimo = calendar.monthrange(ano, mes)[1]
    return _limite(date(ano, mes, 1), date(ano, mes, ultimo), hoje)


def _ano_solto(achado: re.Match[str], hoje: date) -> tuple[str, str] | None:
    base = _ano(achado.group(1), hoje)
    if base is None:
        return None
    return _limite(base[0], base[1], hoje)


def _semana_atual(hoje: date) -> tuple[str, str] | None:
    inicio = hoje - timedelta(days=hoje.weekday())
    return _limite(inicio, hoje, hoje)


def _semana_passada(hoje: date) -> tuple[str, str] | None:
    esta = hoje - timedelta(days=hoje.weekday())
    inicio = esta - timedelta(days=7)
    return _limite(inicio, esta - timedelta(days=1), hoje)


def _mes_atual(hoje: date) -> tuple[str, str] | None:
    return _limite(hoje.replace(day=1), hoje, hoje)


def _mes_passado(hoje: date) -> tuple[str, str] | None:
    fim = hoje.replace(day=1) - timedelta(days=1)
    return _limite(fim.replace(day=1), fim, hoje)


def _ano_atual(hoje: date) -> tuple[str, str] | None:
    return _limite(date(hoje.year, 1, 1), hoje, hoje)


def _ano_passado(hoje: date) -> tuple[str, str] | None:
    ano = hoje.year - 1
    return _limite(date(ano, 1, 1), date(ano, 12, 31), hoje)


def _ontem(hoje: date) -> tuple[str, str] | None:
    dia = hoje - timedelta(days=1)
    return _limite(dia, dia, hoje)


def _hoje(hoje: date) -> tuple[str, str] | None:
    return _limite(hoje, hoje, hoje)


def _fixo(ler):
    def interno(achado: re.Match[str], hoje: date) -> tuple[str, str] | None:
        del achado
        return ler(hoje)

    return interno


_EXPRESSOES = (
    (50, re.compile(r"\b(\d{2}/\d{2}/\d{4})\s*(?:a|ate|e)\s*(\d{2}/\d{2}/\d{4})\b"), _intervalo_datas),
    (40, re.compile(r"\b(?:de\s+|entre\s+)?(19\d{2}|20\d{2})\s*(?:a|ate|e)\s*(19\d{2}|20\d{2})\b"), _intervalo_anos),
    (30, re.compile(rf"\b(?:de\s+)?({_MES})\s+(?:a|ate)\s+({_MES})(?:\s+de)?\s+(19\d{{2}}|20\d{{2}})\b"), _meses),
    (30, re.compile(r"\b(primeiro|segundo)\s+semestre\s+de\s+(19\d{2}|20\d{2})\b"), _semestre),
    (
        36,
        re.compile(
            rf"\b(?:(?:no dia|dia)\s+)?({_DIA_TOKEN}|\d{{1,2}})(?:º|°)?\s+de\s+({_MES})"
            rf"(?:\s+de\s+(19\d{{2}}|20\d{{2}}))?\b"
        ),
        _dia,
    ),
    (28, re.compile(rf"\b(?:em\s+|de\s+)?({_MES})\s+de\s+(19\d{{2}}|20\d{{2}})\b"), _mes),
    (25, re.compile(r"\b(?:no ano de\s+|ano de\s+|durante\s+|em\s+|de\s+)?(19\d{2}|20\d{2})\b"), _ano_solto),
    (20, re.compile(r"\bsemana passada\b"), _fixo(_semana_passada)),
    (20, re.compile(r"\b(?:nesta|nessa|desta|esta|essa)\s+semana\b"), _fixo(_semana_atual)),
    (20, re.compile(r"\bmes passado\b"), _fixo(_mes_passado)),
    (20, re.compile(r"\b(?:neste|nesse|deste|este|esse)\s+mes\b"), _fixo(_mes_atual)),
    (20, re.compile(r"\bano passado\b"), _fixo(_ano_passado)),
    (20, re.compile(r"\b(?:neste|nesse|deste|este|esse)\s+ano\b"), _fixo(_ano_atual)),
    (20, re.compile(r"\bontem\b"), _fixo(_ontem)),
    (20, re.compile(r"\bhoje\b"), _fixo(_hoje)),
)
