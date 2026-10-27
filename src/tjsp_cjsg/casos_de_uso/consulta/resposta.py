"""Monta o texto da resposta a partir das decisões que a ferramenta devolveu."""

from __future__ import annotations

import re
import unicodedata

from tjsp_cjsg.casos_de_uso.consulta.contexto import (
    _anterior_ementa,
    _avisos,
    _continuidade,
    _corte,
    _JUNTADA,
)


def _sem_acento(texto: str) -> str:
    normal = unicodedata.normalize("NFKD", texto)
    return "".join(char for char in normal if not unicodedata.combining(char)).casefold()


_CNJ = re.compile(r"\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}")
_PROCESSO_CAMPO = re.compile(
    r"^\s*(?:\d{1,2}\.\s*)?(?:\*\*)?(?:n[úu]mero do processo|processo)(?:\*\*)?\s*:",
    re.I,
)


def incluir_ementas(
    texto: str,
    decisoes: list[dict],
    *,
    total: int | None = None,
    mostradas: int | None = None,
    filtros: dict | None = None,
    ampla: bool = False,
) -> str:
    """Coloca a ementa inteira de cada processo citado, uma vez só, junto dele."""
    linhas = texto.split("\n")
    oficiais = [
        " ".join(str(item.get("ementa") or "").split())
        for item in decisoes
        if str(item.get("ementa") or "").strip()
    ]
    for item in decisoes:
        ementa = " ".join(str(item.get("ementa") or "").split())
        processo = str(item.get("processo") or "").strip()
        if not ementa:
            continue
        linhas = _sem_copia(linhas, ementa)
        linhas = _colocar_ementa(linhas, ementa, processo, oficiais)
    oficiais_texto = set(oficiais)
    if oficiais_texto:
        linhas = [
            linha
            for linha in linhas
            if not linha.strip().startswith("Ementa:") or _corpo_ementa(linha) in oficiais_texto
        ]
    linhas = _garantir_ementas(linhas, decisoes)
    fechado = _com_fechamento("\n".join(linhas).strip(), decisoes, filtros or {})
    quantidade = mostradas if mostradas is not None else len(decisoes)
    return _com_total(
        fechado,
        total,
        quantidade,
        ampla=ampla,
        decisoes=decisoes,
        filtros=filtros or {},
    )


_CONVITE = (
    "Caso queira explorar mais julgados ou refinar a busca, "
    "dá para ajustar o recorte e manter o tema."
)
_DESPEDIDA = "Se precisar de outro recorte, é só dizer."
_PASSOS_GENERICOS = (
    "- Período: datas de início e fim do julgamento.",
    "- Classe: o tipo de processo, como uma apelação.",
    "- Expressão mais específica: um termo mais estreito da ementa.",
)
_FECHAMENTO = "\n".join(
    [
        "Próximos passos",
        "",
        _CONVITE,
        "",
        *_PASSOS_GENERICOS,
        "",
        _DESPEDIDA,
    ]
)
_FECHAMENTO_CURTO = "\n".join(["Próximos passos", "", *_PASSOS_GENERICOS])
def _com_fechamento(texto: str, decisoes: list[dict] | None = None, filtros: dict | None = None) -> str:
    """Se o modelo já fechou a conversa, o bloco fica. A função só escreve quando ele falta."""
    if not any(_PROCESSO_CAMPO.match(linha.replace("**", "")) for linha in texto.split("\n")):
        return texto
    if re.search(r"próximos passos", texto, re.I):
        return texto
    return f"{texto.rstrip()}\n\n{_montar_fechamento(decisoes or [], filtros or {})}"


def _montar_fechamento(decisoes: list[dict], filtros: dict) -> str:
    periodo = _sugerir_periodo(decisoes, filtros)
    classe = _sugerir_classe(decisoes, filtros)
    expressao = _sugerir_expressao(decisoes, filtros)
    curto = _continuidade.get()
    if not any((periodo, classe, expressao)):
        return _FECHAMENTO_CURTO if curto else _FECHAMENTO
    linhas = ["Próximos passos", ""]
    if not curto:
        linhas.extend([_CONVITE, ""])
    linhas.extend(
        [
            _passo("Período", f"o {periodo}" if periodo else "", "datas de início e fim do julgamento."),
            _passo("Classe", classe, "o tipo de processo, como uma apelação."),
            _passo(
                "Expressão mais específica",
                f'"{expressao}"' if expressao else "",
                "um termo mais estreito da ementa.",
            ),
        ]
    )
    if not curto:
        linhas.extend(["", _DESPEDIDA])
    return "\n".join(linhas)


def _passo(rotulo: str, valor: str, vazio: str) -> str:
    if not valor:
        return f"- {rotulo}: {vazio}"
    return f"- {rotulo}: {valor if valor.endswith('.') else valor + '.'}"


def _sugerir_periodo(decisoes: list[dict], filtros: dict) -> str:
    if filtros.get("inicio"):
        return ""
    anos = [
        int(str(item.get("data_julgamento"))[-4:])
        for item in decisoes
        if re.fullmatch(r"\d{2}/\d{2}/\d{4}", str(item.get("data_julgamento") or ""))
    ]
    if not anos:
        return ""
    return f"ano de {max(anos)}"


def _sugerir_classe(decisoes: list[dict], filtros: dict) -> str:
    atual = str(filtros.get("classe_nome") or "").strip().casefold()
    return _outro(_mais_comum(decisoes, "classe"), atual)


_RUÍDO = {
    "apelacao",
    "criminal",
    "civel",
    "recurso",
    "recursos",
    "acordao",
    "ementa",
    "julgado",
    "julgados",
    "direito",
    "processo",
    "tjsp",
    "provid",
    "provido",
    "desprovido",
    "negado",
    "provimento",
    "camara",
    "julgador",
    "relator",
    "comarca",
    "foro",
    "vara",
    "julgamento",
    "registro",
    "orgao",
}


def _sugerir_expressao(decisoes: list[dict], filtros: dict) -> str:
    termos = _termos_repetidos(decisoes, filtros)
    if len(termos) >= 2:
        return f"{termos[0]} {termos[1]}"
    return termos[0] if termos else ""


def _termos_repetidos(decisoes: list[dict], filtros: dict) -> list[str]:
    usados = {_chave(palavra) for palavra in _palavras(f"{filtros.get('ementa') or ''} {filtros.get('livre') or ''}")}
    contagem: dict[str, int] = {}
    forma: dict[str, str] = {}
    for item in decisoes:
        vistas: set[str] = set()
        for palavra in _palavras(_sem_citacao(str(item.get("ementa") or ""))):
            chave = _chave(palavra)
            if chave in usados or chave in _RUÍDO or len(chave) < 5 or chave in vistas:
                continue
            vistas.add(chave)
            contagem[chave] = contagem.get(chave, 0) + 1
            forma.setdefault(chave, palavra.lower())
    return [
        forma[chave]
        for chave, vezes in sorted(contagem.items(), key=lambda par: (-par[1], par[0]))
        if vezes >= 2
    ][:3]


def _mais_comum(decisoes: list[dict], campo: str) -> str:
    contagem: dict[str, int] = {}
    for item in decisoes:
        valor = str(item.get(campo) or "").strip()
        if valor:
            contagem[valor] = contagem.get(valor, 0) + 1
    if not contagem:
        return ""
    return sorted(contagem, key=lambda valor: (-contagem[valor], valor))[0]


def _outro(valor: str, atual: str) -> str:
    if not valor or valor.casefold() == atual:
        return ""
    return valor


def _sem_citacao(ementa: str) -> str:
    return re.split(r"\s*\((?:TJ|TRT)", ementa, maxsplit=1)[0]


def _palavras(texto: str) -> list[str]:
    return re.findall(r"[0-9A-Za-zÀ-ÿ]{4,}", texto)


def _chave(palavra: str) -> str:
    normal = unicodedata.normalize("NFKD", palavra)
    sem_acento = "".join(char for char in normal if not unicodedata.combining(char))
    return sem_acento.lower()


def _texto_da_consulta(consulta: dict) -> str:
    """A resposta com decisões sai da ferramenta, não do texto do modelo."""
    decisoes = list(consulta["decisoes"])
    total = consulta["total"]
    linhas: list[str] = []
    if isinstance(total, int):
        linhas.append(
            f"A consulta encontrou {_milhar(total)} {'julgado' if total == 1 else 'julgados'}."
        )
        if total > len(decisoes):
            if len(decisoes) == 1:
                linhas.append("A decisão abaixo é uma amostra.")
            else:
                linhas.append(f"As {len(decisoes)} decisões abaixo são uma amostra.")
        linhas.append("")
    for item in decisoes:
        processo = str(item.get("processo") or "").strip()
        if not processo:
            continue
        linhas.append(f"Processo: {processo}")
        if item.get("classe"):
            linhas.append(f"Classe: {item['classe']}")
        if item.get("relator"):
            linhas.append(f"Relator: {item['relator']}")
        if item.get("orgao_julgador"):
            linhas.append(f"Órgão Julgador: {item['orgao_julgador']}")
        if item.get("data_julgamento"):
            linhas.append(f"Data do Julgamento: {item['data_julgamento']}")
        if item.get("link"):
            linhas.append(f"Link: {item['link']}")
        linhas.append("")
    return "\n".join(linhas).strip()


_CAMPOS_DA_DECISAO = ("processo", "classe", "relator", "orgao_julgador", "data_julgamento", "ementa", "link")


def estrutura_da_consulta(consulta: dict) -> dict:
    """As decisões como dados, para a interface do MCP. A ementa segue inteira."""
    filtros = consulta.get("filtros") if isinstance(consulta.get("filtros"), dict) else {}
    decisoes = [
        {campo: str(item.get(campo) or "").strip() for campo in _CAMPOS_DA_DECISAO}
        for item in consulta.get("decisoes") or []
        if str(item.get("processo") or "").strip()
    ]
    return {
        "tribunal": str(filtros.get("tribunal") or "TJSP"),
        "total": consulta.get("total") if isinstance(consulta.get("total"), int) else None,
        "pagina": int(filtros.get("pagina") or 1) if str(filtros.get("pagina") or "1").isdigit() else 1,
        "ementa": str(filtros.get("ementa") or ""),
        "busca_ampla": bool(consulta.get("busca_ampla")),
        "decisoes": decisoes,
    }


def _estouro(valor: object) -> bool:
    return _limite_de_geracao(valor)


def _limite_de_geracao(valor: object) -> bool:
    texto = str(valor).lower().replace("_", "")
    return (
        "maximum token" in texto
        or "maxtoken" in texto
        or "token limit" in texto
        or "outputtoken" in texto
        or "context window" in texto
        or "contextwindow" in texto
    )


_ACHADO = re.compile(
    r"(encontr\w*|retorn\w*|ach(?:ou|ei)|localiz\w*|total(?:\s+de)?)"
    r"([^.\n]{0,40}?)"
    r"(\d{1,3}(?:\.\d{3})+|\d+)",
    re.I,
)


def _com_total(
    texto: str,
    total: int | None,
    mostradas: int,
    *,
    ampla: bool = False,
    decisoes: list[dict] | None = None,
    filtros: dict | None = None,
) -> str:
    """A quantidade é o total do tribunal. A lista devolvida pode ser só uma amostra."""
    if not isinstance(total, int) or mostradas <= 0 or (total == mostradas and not ampla):
        return _com_linha(texto, filtros or {})
    linhas = texto.split("\n")
    corte = next(
        (i for i, linha in enumerate(linhas) if _PROCESSO_CAMPO.match(linha.replace("**", ""))),
        len(linhas),
    )
    intro = [_trocar_contagem(linha, total, mostradas) for linha in linhas[:corte]]
    junto = "\n".join(intro)
    if ampla and not re.search(r"busca é ampla|pesquisa ampla", junto, re.I):
        termos = _termos_repetidos(decisoes or [], filtros or {})
        intro = [_frase_ampla(total, mostradas, termos), "", *intro]
    elif not _tem_total(junto, total):
        frase = f"A consulta encontrou {_milhar(total)} {'julgado' if total == 1 else 'julgados'}."
        if mostradas < total:
            if mostradas == 1:
                frase += " A decisão abaixo é uma amostra."
            else:
                frase += f" As {_milhar(mostradas)} decisões abaixo são uma amostra."
        intro = [frase, "", *intro]
    elif mostradas < total and not re.search(r"amostra", junto, re.I):
        intro = _acrescentar_amostra(intro, mostradas)
    return _com_linha("\n".join(intro + linhas[corte:]).strip(), filtros or {})


def _com_linha(texto: str, filtros: dict) -> str:
    """A consulta que valeu fica numa linha, antes das decisões."""
    linha = _linha_da_consulta(filtros)
    if not linha or linha in texto:
        return texto
    partes = texto.split("\n\n", 1)
    if partes and re.match(r"A busca é ampla|A consulta encontrou|Encontrei", partes[0]):
        if len(partes) == 1:
            return f"{partes[0]}\n\n{linha}"
        return f"{partes[0]}\n\n{linha}\n\n{partes[1]}"
    return f"{linha}\n\n{texto}" if texto else linha


def _linha_da_consulta(filtros: dict) -> str:
    if not isinstance(filtros, dict):
        return ""
    if not any(
        str(filtros.get(chave) or "").strip()
        for chave in ("ementa", "livre", "processo", "inicio", "classe", "classe_nome", "excluir_classe", "tribunal")
    ):
        return ""
    corte = str(filtros.get("tribunal") or _corte.get() or "TJSP")
    partes: list[str] = []
    ementa = str(filtros.get("ementa") or "").strip()
    if ementa:
        partes.append(f'ementa "{ementa}"')
    livre = str(filtros.get("livre") or "").strip()
    if livre:
        partes.append(f'expressão "{livre}"')
    processo = str(filtros.get("processo") or "").strip()
    if processo:
        partes.append(f"processo {processo}")
    inicio = str(filtros.get("inicio") or "").strip()
    fim = str(filtros.get("fim") or "").strip()
    if inicio and fim:
        quando = "juntada" if corte in _JUNTADA else "julgamento"
        partes.append(f"{quando} de {inicio} a {fim}")
    excluir = str(filtros.get("excluir_classe") or "").strip()
    classe = str(filtros.get("classe_nome") or "").strip()
    if not classe:
        bruto = str(filtros.get("classe") or "").strip()
        if bruto and not bruto.isdigit():
            classe = bruto
    if excluir:
        partes.append(f"a amostra deixa de fora a classe {excluir}")
    elif classe:
        partes.append(f"classe {classe}")
    else:
        partes.append("sem classe")
    pagina = str(filtros.get("pagina") or "1")
    partes.append(f"página {pagina}")
    linha = f"Consulta no {corte}: " + ", ".join(partes) + "."
    extras = list(_avisos.get())
    if excluir:
        extras.append("O total é o de todas as classes.")
    atual = ementa
    anterior = _anterior_ementa.get()
    if _variante_de_numero(anterior, atual):
        extras.append("Singular e plural são consultas diferentes.")
    avisos = [aviso for aviso in extras if aviso not in linha]
    if avisos:
        linha = f"{linha} {' '.join(avisos)}"
    return linha


def _variante_de_numero(antes: str, depois: str) -> bool:
    if not antes or not depois:
        return False
    if _sem_acento(antes) == _sem_acento(depois):
        return False
    return _radical(antes) == _radical(depois)


def _radical(texto: str) -> str:
    palavras = []
    for palavra in _sem_acento(texto).split():
        if palavra.endswith("oes") and len(palavra) > 4:
            palavra = palavra[:-3] + "ao"
        elif palavra.endswith("ais") and len(palavra) > 4:
            palavra = palavra[:-3] + "al"
        elif palavra.endswith("eis") and len(palavra) > 4:
            palavra = palavra[:-3] + "el"
        elif palavra.endswith("ns") and len(palavra) > 3:
            palavra = palavra[:-2] + "m"
        elif palavra.endswith("s") and not palavra.endswith("ss") and len(palavra) > 3:
            palavra = palavra[:-1]
        palavras.append(palavra)
    return " ".join(palavras)


def _frase_ampla(total: int, mostradas: int, termos: list[str]) -> str:
    julgados = "julgado" if total == 1 else "julgados"
    if mostradas >= total:
        frase = f"A busca é ampla. Encontrei {_milhar(total)} {julgados}."
    elif mostradas == 1:
        frase = (
            f"A busca é ampla. Encontrei {_milhar(total)} {julgados}, "
            "então a decisão abaixo é uma amostra."
        )
    else:
        frase = (
            f"A busca é ampla. Encontrei {_milhar(total)} {julgados}, "
            f"então as {_milhar(mostradas)} decisões abaixo são uma amostra."
        )
    if termos:
        exemplos = ", ".join(f'"{termo}"' for termo in termos)
        frase += f" Para restringir, um período, uma classe ou um termo mais específico ajudam, como {exemplos}."
    else:
        frase += " Para restringir, vale um período, uma classe ou uma expressão mais específica."
    return frase


def _trocar_contagem(linha: str, total: int, mostradas: int) -> str:
    def trocar(achado: re.Match[str]) -> str:
        valor = int(achado.group(3).replace(".", ""))
        if valor != mostradas or valor == total:
            return achado.group(0)
        return f"{achado.group(1)}{achado.group(2)}{_milhar(total)}"

    return _ACHADO.sub(trocar, linha)


def _tem_total(texto: str, total: int) -> bool:
    if _milhar(total) in texto:
        return True
    return re.search(rf"(?<!\d){total}(?!\d)", texto) is not None


def _acrescentar_amostra(linhas: list[str], mostradas: int) -> list[str]:
    if mostradas == 1:
        frase = "A decisão abaixo é uma amostra."
    else:
        frase = f"As {_milhar(mostradas)} decisões abaixo são uma amostra."
    for indice, linha in enumerate(linhas):
        if linha.strip():
            linhas.insert(indice + 1, frase)
            return linhas
    return [frase, *linhas]


def _milhar(valor: int) -> str:
    return f"{valor:,}".replace(",", ".")


def _garantir_ementas(linhas: list[str], decisoes: list[dict]) -> list[str]:
    """A ementa oficial de cada decisão entra na resposta. Ela não é omitida."""
    texto = "\n".join(linhas)
    faltantes: list[str] = []
    for item in decisoes:
        ementa = " ".join(str(item.get("ementa") or "").split())
        processo = str(item.get("processo") or "").strip()
        if not ementa or _ementa_presente(texto, ementa):
            continue
        indice = _indice_processo(linhas, processo)
        if indice is not None:
            linhas.insert(indice + 1, f"Ementa: {ementa}")
            texto = "\n".join(linhas)
            continue
        if processo:
            faltantes.append(f"Processo: {processo}")
        faltantes.append(f"Ementa: {ementa}")
        if item.get("classe"):
            faltantes.append(f"Classe: {item['classe']}")
        if item.get("orgao_julgador"):
            faltantes.append(f"Órgão Julgador: {item['orgao_julgador']}")
        if item.get("data_julgamento"):
            faltantes.append(f"Data do Julgamento: {item['data_julgamento']}")
        if item.get("link"):
            faltantes.append(f"Link: {item['link']}")
        faltantes.append("")
    if not faltantes:
        return linhas
    extra = "\n".join(faltantes).strip()
    junto = "\n".join(linhas).strip()
    titulo = re.search(r"(?im)^[ \t]*próximos passos\b", junto)
    if titulo is None:
        return f"{junto}\n\n{extra}".split("\n")
    antes = junto[: titulo.start()].rstrip()
    return f"{antes}\n\n{extra}\n\n{junto[titulo.start():].lstrip()}".split("\n")


def _ementa_presente(texto: str, ementa: str) -> bool:
    return ementa in " ".join(texto.split())


def _colocar_ementa(
    linhas: list[str],
    ementa: str,
    processo: str,
    oficiais: list[str],
) -> list[str]:
    """A ementa oficial fica na decisão citada. O que não foi citado não vai para o fim."""
    bloco = f"Ementa: {ementa}"
    indice = _indice_processo(linhas, processo)
    if indice is None:
        return linhas

    fim = _fim_da_decisao(linhas, indice, processo)
    novas: list[str] = []
    for i, linha in enumerate(linhas):
        if linha.strip().startswith("Ementa:") and (
            indice < i < fim or _descarta_ementa(_corpo_ementa(linha), ementa, oficiais)
        ):
            continue
        novas.append(linha)
        if i == indice:
            novas.append(bloco)
    return novas


def _indice_processo(linhas: list[str], processo: str) -> int | None:
    if not processo:
        return None
    for i, linha in enumerate(linhas):
        limpa = linha.replace("**", "")
        if _PROCESSO_CAMPO.match(limpa) and processo in limpa:
            return i
    if not _CNJ.search(processo):
        return None
    for i, linha in enumerate(linhas):
        limpa = linha.replace("**", "")
        if processo in limpa and not limpa.strip().lower().startswith("ementa:"):
            return i
    return None


def _fim_da_decisao(linhas: list[str], inicio: int, processo: str) -> int:
    for i in range(inicio + 1, len(linhas)):
        limpa = linhas[i].replace("**", "")
        if re.match(r"^\s*próximos passos\b", limpa, re.I):
            return i
        if _PROCESSO_CAMPO.match(limpa) and processo not in limpa:
            return i
        numeros = _CNJ.findall(limpa)
        if any(numero != processo for numero in numeros):
            return i
    return len(linhas)


def _descarta_ementa(corpo: str, ementa: str, oficiais: list[str]) -> bool:
    if not corpo or corpo == ementa:
        return True
    if corpo in oficiais:
        return False
    return corpo in ementa


def _corpo_ementa(linha: str) -> str:
    return " ".join(linha.strip().removeprefix("Ementa:").split())


def _sem_copia(linhas: list[str], ementa: str) -> list[str]:
    """Mantém a linha Ementa e tira o mesmo texto do restante da resposta."""
    chave = " ".join(ementa.split())
    palavras = chave.split()
    padrao = re.compile(r"\s+".join(re.escape(palavra) for palavra in palavras))
    viu = False
    novas: list[str] = []
    for linha in linhas:
        limpa = linha.strip()
        if limpa.startswith("Ementa:"):
            corpo = _corpo_ementa(limpa)
            if corpo == chave:
                if viu:
                    continue
                viu = True
                novas.append(f"Ementa: {chave}")
                continue
            novas.append(f"Ementa: {corpo}")
            continue
        normalizada = " ".join(limpa.split())
        if len(normalizada) >= 80 and normalizada in chave:
            continue
        if len(palavras) >= 3 and padrao.search(linha):
            resto = re.sub(r"\s+", " ", padrao.sub(" ", linha)).strip(" ,;.:-–—")
            if resto:
                novas.append(resto)
            continue
        novas.append(linha)
    return novas


