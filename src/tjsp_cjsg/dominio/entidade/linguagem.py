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
_PAGINA = re.compile(
    r"\b(?:proxim[ao] pagin\w*|pagina\s*[123]|outra pagina|mais uma pagina|ver mais)\b"
)
_ABERTA = re.compile(
    r"\b(?:por que|porque|explica|explique|resuma|resumir|resumo|tese|chance|"
    r"procede|parecer|diferenca|compare|compara|obrigad|valeu|entendi|qual)\b"
)
_SOBRE = re.compile(r"\b(?:o que (?:diz|fala|ha) sobre|sobre)\b")
_TAMBEM = re.compile(r"\btambem\b")
_SEM_DATA = re.compile(
    r"\b(?:"
    r"sem\s+(?:o\s+|a\s+)?(?:filtro|recorte)\s+de\s+(?:data|datas|periodo)"
    r"|sem\s+(?:o\s+|a\s+)?periodo"
    r"|sem\s+(?:a\s+|o\s+)?(?:data|datas)"
    r"|(?:ignora(?:r)?|ignore|desconsidera(?:r)?|esquece(?:r)?|tira(?:r)?|tire|"
    r"remove(?:r)?|retira(?:r)?|descarta(?:r)?|cancela(?:r)?|deixa(?:r)?|deixe)"
    r"\s+(?:de\s+fora\s+)?(?:o\s+|a\s+|os\s+|as\s+)?(?:filtro\s+de\s+|recorte\s+de\s+)?(?:data|datas|periodo)"
    r"|qualquer\s+(?:data|periodo|intervalo)"
    r"|todas\s+as\s+datas"
    r"|sem\s+(?:o\s+|esse\s+|este\s+)?intervalo"
    r"|(?:ignora(?:r)?|ignore|desconsidera(?:r)?|esquece(?:r)?|tira(?:r)?|tire|"
    r"remove(?:r)?|retira(?:r)?|descarta(?:r)?|cancela(?:r)?|deixa(?:r)?|deixe)"
    r"\s+(?:de\s+fora\s+)?(?:esse\s+|este\s+|o\s+|a\s+|os\s+|as\s+)?intervalo"
    r"|nao\s+(?:usa|use|usar|filtra|filtre|filtrar|quero|queria)\s+(?:mais\s+)?(?:por\s+)?"
    r"(?:o\s+|a\s+)?(?:filtro\s+de\s+)?(?:data|datas|periodo)"
    r")\b"
)
_REFERENCIA = re.compile(
    r"\b(?:sobre\s+)?(?:esse|este|nesse|neste|aquele|mesmo)\s+(?:tema|assunto|caso)\b"
    r"|\bsobre\s+(?:isso|esse|este|nesse|neste|aquele)\b"
    r"|\baqui\b"
)
_LUGAR = re.compile(
    r"\b(?:em|no|na|do|da)\s+"
    r"(?:sao paulo|acre|alagoas|amazonas|mato grosso do sul|bahia|distrito federal|"
    r"espirito santo|santa catarina|campinas|"
    r"tjsp|tjac|tjal|tjam|tjms|tjba|tjdft|tjes|tjpa|tjsc|trt-?15)\b"
)
_MES_SOLTO = 18
_COMANDO_INTEIRO = re.compile(
    r"^(?:pode\s+|quero\s+|manda\s+|faz\s+)?(?:a\s+|o\s+)?"
    r"(?:pesquisar|pesquise|pesquisa|buscar|busque|busca|procurar|procure)"
    r"(?:\s+assim|\s+agora)?\.?$"
)
_COMECA_COMANDO = re.compile(
    r"^(?:pode\s+|quero\s+|manda\s+|faz\s+)?(?:a\s+|o\s+)?"
    r"(?:pesquisar|pesquise|buscar|busque|procurar|procure)\b"
)
_ACEITE = re.compile(
    r"^(?:sim|ok|okay|isso|claro|confirmo|confirmado|pode ser|assim esta bom|pode seguir)\.?$"
)
_CONVERSA = {
    "pode", "ser", "isso", "essa", "esse", "esses", "essas", "ver", "mais",
    "mostra", "mostrar", "lista", "listar", "sim", "explica", "explique",
    "porque", "por", "quando", "onde", "qual", "quais", "como", "assim",
    "obrigado", "obrigada", "valeu", "entendi", "certo", "claro", "ta",
    "proxima", "proximo", "pagina", "outro", "outra", "outros",
}
_CLASSE_LIVRE = re.compile(r"\b(?:qualquer classe|todas as classes|sem classe)\b")
_CLASSE_FORA = re.compile(
    r"\b(?:menos|exceto|fora)\s+(?:a\s+)?(?:classe\s+)?"
    r"(.+?)(?=\s+(?:em|no ano|entre|desde)\b|\s*$)"
)
_CLASSE_SEM = re.compile(r"\bsem\s+(?:a\s+)?classe\s+(.+?)(?=\s+(?:em|no ano|entre|desde)\b|\s*$)")
_CLASSE_NAO = re.compile(
    r"\bque\s+nao\s+(?:seja|sejam)\s+(?:uma\s+|a\s+)?(?:classe\s+)?"
    r"(.+?)(?=\s+(?:em|no ano|entre|desde)\b|\s*$)"
)
_TERMO = re.compile(
    r"\b(?:o termo|os termos|a palavra|as palavras|a expressao)\s+"
    r"(?:(?:seria|seriam|sao|eh|e)\s+|:\s*)?"
    r"(.+?)(?=\s+e\s+(?:o|a)\s+(?:filtro|data|periodo)|\s*$)"
)
_SOLTAS = {
    "a", "ano", "ao", "aos", "apenas", "as", "assim", "busca", "buscar", "busque",
    "com", "consulta", "consultar", "da", "das", "de", "decisao", "decisoes",
    "claro", "confirmo", "confirmado",
    "deixa", "deixar", "deixe", "descarta", "descartar", "desconsidera", "desconsiderar",
    "devolva", "diz", "dizer", "do", "dos", "e", "eh", "em", "entao", "entre",
    "esquece", "esquecer", "esse", "este", "ignora", "ignore", "ignorar", "intervalo", "isso",
    "eu", "expressao", "favor", "filtro", "filtros", "foram", "hoje", "julgado",
    "julgados", "julgamento", "manter", "mantendo", "me", "mesma", "mesmo",
    "na", "nao", "nas", "no", "nos", "o", "ok", "okay", "os", "palavra",
    "palavras", "para", "periodo", "pode", "por", "porfavor", "posso", "poderia",
    "pesquisa", "pesquisar", "pesquise", "procurar", "procure", "remove", "remover", "retira", "retirar", "sim",
    "quais", "que", "quero", "recorte", "resultado", "resultados", "se",
    "seria", "seriam", "so", "sobre", "tambem", "termo", "termos", "tira", "tirar", "tire",
    "um", "uma",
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
        dobrado = _dobrar(frase)
        tambem = _TAMBEM.search(dobrado)
        if tambem and ementa and not _SOBRE.search(dobrado) and not _PAGINA.search(dobrado):
            extra = tema_dito(frase[tambem.end() :], hoje)
            if extra:
                ementa = f"{ementa} {extra}".strip()
            continue
        ementa = _acumular_tema(ementa, tema_dito(frase, hoje))
    return ementa


def ementa_do_fio(frases: list[str], gravada: str, hoje: date) -> str:
    """A ementa do fio inteiro. Narrativa e referência ao tema mantêm a ementa da última busca."""
    nomeada = ""
    depois = False
    for frase in frases:
        dobrado = _dobrar(frase)
        tambem = _TAMBEM.search(dobrado)
        if tambem and nomeada and not _SOBRE.search(dobrado) and not _PAGINA.search(dobrado):
            extra = tema_dito(frase[tambem.end() :], hoje)
            if extra:
                nomeada = f"{nomeada} {extra}".strip()
                depois = False
            continue
        dito = tema_dito(frase, hoje)
        if dito:
            nomeada = _acumular_tema(nomeada, dito)
            depois = False
            continue
        if _mantem_a_busca(dobrado, hoje):
            depois = True
    if depois and gravada:
        return gravada
    return nomeada or gravada


def tema_dito(texto: str, hoje: date) -> str:
    """O tema desta frase. Vazio quando ela só muda a data, cita o tema ou conta o caso."""
    original = " ".join(texto.split())
    if not original or _PROCESSO.fullmatch(original):
        return ""
    dobrado = _dobrar(original)
    if _REPETE.search(dobrado) or _PAGINA.search(dobrado):
        return ""
    if _ABERTA.search(dobrado) and not _SOBRE.search(dobrado):
        return ""
    alinhado, dobrado = _sem_instrucao(original)
    periodos = _periodos(dobrado, hoje)
    termo = _termo_explicito(dobrado)
    exclusao = _exclusao_de_classe(original, dobrado)
    origem = _sem_trechos(alinhado, [(exclusao[0], exclusao[1])]) if exclusao else alinhado
    expressao = None if exclusao else _expressao(_sem_trechos(origem, [(item[1], item[2]) for item in periodos]))
    if expressao:
        return expressao
    if len(_dobrar(original).split()) > 8 and not termo:
        return ""
    return _tema(origem, periodos, termo)


def _acumular_tema(ementa: str, dito: str) -> str:
    """Um não sozinho acrescenta o operador. Um tema novo substitui o anterior."""
    if not dito:
        return ementa
    if _so_negacao(dito):
        return f"{ementa} {dito}".strip() if ementa else ementa
    return dito


def so_confirma(texto: str) -> bool:
    """A frase inteira só manda pesquisar ou aceita o filtro que já está montado."""
    dobrado = _dobrar(" ".join(texto.split()))
    return bool(_COMANDO_INTEIRO.match(dobrado) or _ACEITE.match(dobrado))


def intencao(texto: str, filtros: dict[str, str] | None, etapa: str, hoje: date) -> str:
    """filtro enquanto o recorte está aberto. pesquisa quando a busca já pode sair. modelo numa pergunta aberta."""
    original = " ".join(texto.split())
    if not original:
        return "filtro"
    anterior = filtros or {}
    dobrado = _dobrar(original)
    if _PAGINA.search(dobrado):
        return "modelo" if etapa == "pesquisa" else "filtro"
    if _COMANDO_INTEIRO.match(dobrado) or _COMECA_COMANDO.match(dobrado):
        return "pesquisa"
    if etapa != "pesquisa" and _ACEITE.match(dobrado) and anterior.get("ementa"):
        return "pesquisa"
    if _ABERTA.search(dobrado) and not _SOBRE.search(dobrado) and not _SEM_DATA.search(dobrado):
        return "modelo"
    dito = tema_dito(original, hoje)
    tem_periodo = any(item[3] for item in _periodos(dobrado, hoje))
    if dito and tem_periodo:
        return "pesquisa"
    if tem_periodo and not dito and not anterior.get("ementa"):
        return "pesquisa"
    if _PROCESSO.fullmatch(original):
        return "pesquisa"
    if etapa == "pesquisa":
        return "pesquisa"
    return "filtro"


def entender(texto: str, filtros: dict[str, str] | None, hoje: date) -> dict[str, str] | None:
    """Devolve os filtros quando a frase diz o período ou o termo. Senão, None."""
    original = " ".join(texto.split())
    if not original:
        return None
    if _PROCESSO.fullmatch(original):
        return _pedido(processo=original)
    anterior = filtros or {}
    pediu_sem_data = _SEM_DATA.search(_dobrar(original)) is not None
    alinhado, dobrado = _sem_instrucao(original)
    alinhado = _PROCESSO.sub(lambda item: " " * len(item.group()), alinhado)
    dobrado = _dobrar(alinhado)
    periodos = _periodos(dobrado, hoje)
    termo = _termo_explicito(dobrado)
    exclusao = _exclusao_de_classe(original, dobrado)
    if pediu_sem_data and not any(item[3] for item in periodos):
        return _sem_o_periodo(alinhado, periodos, termo, exclusao, anterior)
    if _REPETE.search(dobrado) and not periodos and not termo and not exclusao and anterior.get("ementa"):
        return _pedido(
            ementa=anterior.get("ementa", ""),
            inicio=anterior.get("inicio", ""),
            fim=anterior.get("fim", ""),
            classe="" if anterior.get("excluir_classe") else anterior.get("classe", ""),
            livre=anterior.get("livre", ""),
            processo=anterior.get("processo", ""),
            excluir_classe=anterior.get("excluir_classe"),
        )
    if not any(item[3] for item in periodos) and not termo and exclusao is None:
        expressao = _expressao(_sem_trechos(alinhado, [(item[1], item[2]) for item in periodos]))
        if expressao is None:
            if periodos:
                return None
            return _seguinte(alinhado, dobrado, anterior)
        return _pedido_da_expressao(expressao, anterior, periodos, hoje)
    alinhado_tema = _sem_trechos(alinhado, [(exclusao[0], exclusao[1])]) if exclusao else alinhado
    tema = _tema(alinhado_tema, periodos, termo)
    inicio, fim = _datas(periodos, anterior, hoje)
    ementa = tema or _tirar_ano(anterior.get("ementa", ""), inicio, fim)
    if not ementa and not anterior.get("livre") and not anterior.get("processo"):
        if inicio and fim:
            excluir = anterior.get("excluir_classe", "")
            return _pedido(
                inicio=inicio,
                fim=fim,
                classe="" if excluir else anterior.get("classe", ""),
                excluir_classe=excluir or None,
            )
        return None
    if not periodos:
        inicio = anterior.get("inicio", "")
        fim = anterior.get("fim", "")
    expressao = None if exclusao else _expressao(_sem_trechos(alinhado, [(item[1], item[2]) for item in periodos]))
    if expressao:
        return _pedido_da_expressao(expressao, anterior, periodos, hoje, inicio, fim)
    if exclusao is not None:
        return _pedido(
            ementa=ementa,
            inicio=inicio,
            fim=fim,
            livre=anterior.get("livre", ""),
            processo=anterior.get("processo", ""),
            excluir_classe=exclusao[2],
        )
    if tema:
        return _pedido(ementa=ementa, inicio=inicio, fim=fim, tema=tema)
    excluir = anterior.get("excluir_classe", "")
    return _pedido(
        ementa=ementa,
        inicio=inicio,
        fim=fim,
        classe="" if excluir else anterior.get("classe", ""),
        livre=anterior.get("livre", ""),
        processo=anterior.get("processo", ""),
        tema=tema,
        excluir_classe=excluir or None,
    )


def _pedido_da_expressao(
    expressao: str,
    anterior: dict[str, str],
    periodos: list[tuple[int, int, int, str, str]],
    hoje: date,
    inicio: str = "",
    fim: str = "",
) -> dict[str, str] | None:
    """OU, NÃO e aspas vão na ementa, no formato que o e-SAJ aplica."""
    if not periodos:
        inicio = anterior.get("inicio", "")
        fim = anterior.get("fim", "")
    elif not inicio:
        inicio, fim = _datas(periodos, anterior, hoje)
    if _so_negacao(expressao):
        base = _tirar_ano(anterior.get("ementa", ""), inicio, fim)
        if not base:
            return None
        expressao = f"{base} {expressao}"
        return _pedido(
            ementa=expressao,
            inicio=inicio,
            fim=fim,
            classe="" if anterior.get("excluir_classe") else anterior.get("classe", ""),
            livre=anterior.get("livre", ""),
            processo=anterior.get("processo", ""),
            excluir_classe=anterior.get("excluir_classe"),
        )
    return _pedido(ementa=expressao, inicio=inicio, fim=fim)


def _so_negacao(expressao: str) -> bool:
    return all(parte == "NÃO" or parte.startswith("NÃO") for parte in expressao.split(" OU ")) and expressao.startswith("NÃO")


def _expressao(texto: str) -> str | None:
    """Traduz ou/não/aspas para OU, NÃO e aspas. None quando a frase não usa esses operadores."""
    bruto = " ".join(texto.split())
    if not bruto:
        return None
    if not re.search(r"\bnao\b|\bou\b", _dobrar(bruto)) and '"' not in bruto and "“" not in bruto:
        return None
    partes: list[str] = []
    viu = False
    tokens = re.findall(r'"[^"]+"|“[^”]+”|\S+', bruto)
    for indice, token in enumerate(tokens):
        baixo = _dobrar(token.strip(".,;:!?()[]\"'“”"))
        proximo = ""
        if indice + 1 < len(tokens):
            proximo = _dobrar(tokens[indice + 1].strip(".,;:!?()[]\"'“”"))
        if baixo == "nao":
            if proximo in {"quero", "queria", "quis"} or token.endswith(","):
                continue
            partes.append("NÃO")
            viu = True
            continue
        if baixo == "ou":
            partes.append("OU")
            viu = True
            continue
        if token.startswith(("\"", "“")):
            miolo = token.strip(" \"“”")
            if miolo:
                partes.append(f'"{miolo}"')
                viu = True
            continue
        if not baixo or baixo in _SOLTAS or baixo in _MESES:
            continue
        partes.append(token.strip(".,;:!?()[]\"'"))
    while partes and partes[-1] in {"NÃO", "OU"}:
        partes.pop()
    while partes and partes[0] == "OU":
        partes.pop(0)
    if not viu:
        return None
    expressao = " ".join(partes)
    if expressao in {"", "NÃO", "OU"}:
        return None
    return expressao


def _pedido(
    ementa: str = "",
    inicio: str = "",
    fim: str = "",
    classe: str = "",
    livre: str = "",
    processo: str = "",
    tema: str = "",
    excluir_classe: str | None = None,
    sem_data: str = "",
) -> dict[str, str]:
    pedido = {
        "ementa": ementa,
        "inicio": inicio,
        "fim": fim,
        "classe": classe,
        "livre": livre,
        "processo": processo,
        "tema": tema,
    }
    if excluir_classe is not None:
        pedido["excluir_classe"] = excluir_classe
    if sem_data:
        pedido["sem_data"] = sem_data
    return pedido


def _sem_o_periodo(
    alinhado: str,
    periodos: list[tuple[int, int, int, str, str]],
    termo: tuple[int, int] | None,
    exclusao: tuple[int, int, str] | None,
    anterior: dict[str, str],
) -> dict[str, str] | None:
    """A pessoa pediu para tirar o filtro de data. O tema do fio permanece."""
    if exclusao is not None:
        ementa = _tema(_sem_trechos(alinhado, [(exclusao[0], exclusao[1])]), periodos, termo) or anterior.get("ementa", "")
        if not ementa:
            return None
        return _pedido(
            ementa=ementa,
            livre=anterior.get("livre", ""),
            processo=anterior.get("processo", ""),
            excluir_classe=exclusao[2],
            sem_data="1",
        )
    expressao = _expressao(_sem_trechos(alinhado, [(item[1], item[2]) for item in periodos]))
    if expressao and _so_negacao(expressao):
        base = anterior.get("ementa", "")
        if not base:
            return None
        expressao = f"{base} {expressao}"
    if expressao:
        return _pedido(ementa=expressao, sem_data="1")
    tema = _tema(alinhado, periodos, termo)
    if tema:
        return _pedido(ementa=tema, tema=tema, sem_data="1")
    if not any(anterior.get(chave) for chave in ("ementa", "livre", "processo")):
        return None
    excluir = anterior.get("excluir_classe", "")
    return _pedido(
        ementa=anterior.get("ementa", ""),
        classe="" if excluir else anterior.get("classe", ""),
        livre=anterior.get("livre", ""),
        processo=anterior.get("processo", ""),
        excluir_classe=excluir or None,
        sem_data="1",
    )


def _sem_instrucao(original: str) -> tuple[str, str]:
    dobrado = _dobrar(original)
    spans = []
    for expressao in (_SEM_DATA, _REFERENCIA, _LUGAR):
        spans.extend((item.start(), item.end()) for item in expressao.finditer(dobrado))
    if not spans:
        return original, dobrado
    limpo = _sem_trechos(original, spans)
    return limpo, _dobrar(limpo)


def _mantem_a_busca(dobrado: str, hoje: date) -> bool:
    """Narrativa ou referência ao tema já buscado. Uma data sozinha não troca a ementa antiga."""
    if _PAGINA.search(dobrado) or _REPETE.search(dobrado) or _SEM_DATA.search(dobrado):
        return False
    if _ABERTA.search(dobrado) and not _SOBRE.search(dobrado):
        return False
    if _periodos(dobrado, hoje):
        return False
    if _REFERENCIA.search(dobrado):
        return True
    return len(dobrado.split()) > 8


def _exclusao_de_classe(original: str, dobrado: str) -> tuple[int, int, str] | None:
    """O trecho que tira uma classe. O terceiro item é o nome cru, vazio quando a classe sai sem exclusão."""
    nome = _CLASSE_FORA.search(dobrado) or _CLASSE_SEM.search(dobrado) or _CLASSE_NAO.search(dobrado)
    livre = _CLASSE_LIVRE.search(dobrado)
    if nome:
        inicio = min(nome.start(), livre.start()) if livre else nome.start()
        return inicio, nome.end(), original[nome.start(1) : nome.end(1)].strip(" .,;:")
    if livre:
        return livre.start(), livre.end(), ""
    return None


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


def _seguinte(alinhado: str, dobrado: str, anterior: dict[str, str]) -> dict[str, str] | None:
    """Um tema nomeado no fio troca a ementa. Também acrescenta o termo. Pergunta aberta fica de fora."""
    if not any(anterior.get(chave) for chave in ("ementa", "livre", "processo")):
        return None
    if _PAGINA.search(dobrado) or _REPETE.search(dobrado):
        return None
    if _ABERTA.search(dobrado) and not _SOBRE.search(dobrado):
        return None
    inicio = anterior.get("inicio", "")
    fim = anterior.get("fim", "")
    tambem = _TAMBEM.search(dobrado)
    if tambem and not _SOBRE.search(dobrado):
        extra = _tema(alinhado[tambem.end() :], [], None)
        base = anterior.get("ementa", "")
        if not extra or not base or not _tema_util(extra):
            return None
        return _pedido(
            ementa=f"{base} {extra}".strip(),
            inicio=inicio,
            fim=fim,
            classe="" if anterior.get("excluir_classe") else anterior.get("classe", ""),
            livre=anterior.get("livre", ""),
            processo=anterior.get("processo", ""),
            excluir_classe=anterior.get("excluir_classe"),
        )
    tema = _tema(alinhado, [], None)
    if not _tema_util(tema):
        return None
    if not _SOBRE.search(dobrado):
        conteudo = [palavra for palavra in dobrado.split() if palavra not in _SOLTAS]
        if conteudo != [_dobrar(palavra) for palavra in tema.split()]:
            return None
        if len(dobrado.split()) > 8:
            return None
    return _pedido(ementa=tema, inicio=inicio, fim=fim, tema=tema)


def _tema_util(tema: str) -> bool:
    palavras = tema.split()
    if not palavras or len(palavras) > 6:
        return False
    return all(_dobrar(palavra) not in _CONVERSA for palavra in palavras)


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


def _datas(
    periodos: list[tuple[int, int, int, str, str]],
    anterior: dict[str, str],
    hoje: date,
) -> tuple[str, str]:
    validos = [item for item in periodos if item[3]]
    if not validos:
        return "", ""
    prioridade, _comeco, _fim, inicio, fim = max(validos, key=lambda item: (item[0], item[2] - item[1]))
    if prioridade != _MES_SOLTO:
        return inicio, fim
    ano = _ano_gravado(anterior)
    if not ano or inicio[6:] == str(ano):
        return inicio, fim
    trocado = _no_ano(inicio, ano, hoje)
    return trocado if trocado else (inicio, fim)


def _ano_gravado(anterior: dict[str, str]) -> int | None:
    for chave in ("fim", "inicio"):
        valor = str(anterior.get(chave) or "")
        if len(valor) == 10 and valor[6:].isdigit():
            return int(valor[6:])
    return None


def _no_ano(inicio: str, ano: int, hoje: date) -> tuple[str, str] | None:
    try:
        mes = int(inicio[3:5])
        comeco = date(ano, mes, 1)
        ultimo = calendar.monthrange(ano, mes)[1]
    except ValueError:
        return None
    return _limite(comeco, date(ano, mes, ultimo), hoje)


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


def _mes_solto(achado: re.Match[str], hoje: date) -> tuple[str, str] | None:
    mes = _MESES[achado.group(1)]
    ano = hoje.year
    if date(ano, mes, 1) > hoje:
        ano -= 1
    ultimo = calendar.monthrange(ano, mes)[1]
    return _limite(date(ano, mes, 1), date(ano, mes, ultimo), hoje)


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


def _um_ano(hoje: date) -> tuple[str, str] | None:
    try:
        inicio = hoje.replace(year=hoje.year - 1)
    except ValueError:
        inicio = hoje - timedelta(days=365)
    return _limite(inicio, hoje, hoje)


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
    (28, re.compile(rf"\b(?:em\s+|de\s+)?({_MES})(?:\s+de)?\s+(19\d{{2}}|20\d{{2}})\b"), _mes),
    (25, re.compile(r"\b(?:no ano de\s+|ano de\s+|durante\s+|em\s+|de\s+)?(19\d{2}|20\d{2})\b"), _ano_solto),
    (20, re.compile(r"\bsemana passada\b"), _fixo(_semana_passada)),
    (20, re.compile(r"\b(?:nesta|nessa|desta|esta|essa)\s+semana\b"), _fixo(_semana_atual)),
    (20, re.compile(r"\bmes passado\b"), _fixo(_mes_passado)),
    (20, re.compile(r"\b(?:neste|nesse|deste|este|esse)\s+mes\b"), _fixo(_mes_atual)),
    (20, re.compile(r"\bano passado\b"), _fixo(_ano_passado)),
    (20, re.compile(r"\bum ano\b"), _fixo(_um_ano)),
    (20, re.compile(r"\b(?:neste|nesse|deste|este|esse)\s+ano\b"), _fixo(_ano_atual)),
    (20, re.compile(r"\bontem\b"), _fixo(_ontem)),
    (20, re.compile(r"\bhoje\b"), _fixo(_hoje)),
    (_MES_SOLTO, re.compile(rf"\b(?:em\s+|de\s+|no\s+)?({_MES})\b"), _mes_solto),
)
