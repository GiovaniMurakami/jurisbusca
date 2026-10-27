"""Nomes de classe do e-SAJ e o código que o formulário espera."""

from __future__ import annotations

import re
import unicodedata

# código, nome oficial, ramo em que o nome aparece
CLASSES: tuple[tuple[str, str, str], ...] = (
    ("268", "PROCESSO CRIMINAL", "processo criminal"),
    ("308", "Medidas Cautelares", "processo criminal-medidas cautelares"),
    ("14734", "Medidas Protetivas - Criança e Adolescente (Lei 13.431)", "processo criminal"),
    ("10967", "Medidas Protetivas - Estatuto do Idoso Criminal", "processo criminal"),
    ("1268", "Medidas Protetivas de urgência (Lei Maria da Penha) Criminal", "processo criminal"),
    ("309", "Pedido de Busca e Apreensão Criminal", "processo criminal-medidas cautelares"),
    ("310", "Pedido de Quebra de Sigilo de Dados e/ou Telefônico", "processo criminal-medidas cautelares"),
    ("311", "Medidas Investigatórias Sobre Organizações Criminosas", "processo criminal-medidas cautelares"),
    ("11955", "Cautelar Inominada Criminal", "processo criminal-medidas cautelares"),
    ("312", "Pedido de Prisão", "processo criminal"),
    ("314", "Pedido de Prisão Temporária", "processo criminal"),
    ("50003", "Conflito de Competência", "processo criminal"),
    ("50002", "Agravo de Instrumento", "processo criminal"),
    ("50001", "Reclamação", "processo criminal"),
    ("284", "Processo Especial", "processo criminal"),
    ("292", "Processo Especial de Leis Esparsas", "processo criminal"),
    ("14701", "Habeas Data Criminal", "processo criminal"),
    ("12122", "Reclamação Criminal", "processo criminal"),
    ("1710", "Mandado de Segurança Criminal", "processo criminal"),
    ("285", "Processo Especial do Código de Processo Penal", "processo criminal"),
    ("12394", "Revisão Criminal", "revisao criminal"),
    ("288", "Crimes de Calúnia, Injúria e Difamação de Competência do Juiz Singular", "processo criminal"),
    ("291", "Restauração de Autos", "processo criminal"),
    ("1727", "Petição Criminal", "processo criminal"),
    ("281", "Procedimento Comum", "processo criminal"),
    ("10943", "Ação Penal - Procedimento Sumário", "processo criminal"),
    ("283", "Ação Penal - Procedimento Ordinário", "processo criminal"),
    ("277", "Procedimentos Investigatórios", "processo criminal"),
    ("1733", "Procedimento Investigatório Criminal (PIC-MP)", "processo criminal"),
    ("278", "Termo Circunstanciado", "processo criminal"),
    ("279", "Inquérito Policial", "processo criminal"),
    ("1731", "Investigação contra magistrado", "processo criminal"),
    ("271", "Representação Criminal", "processo criminal"),
    ("272", "Representação Criminal/Notícia de Crime", "processo criminal"),
    ("303", "Medidas Garantidoras", "processo criminal"),
    ("307", "Habeas Corpus Criminal", "processo criminal"),
    ("412", "Recursos", "processo criminal"),
    ("413", "Agravo de Execução Penal", "processo criminal"),
    ("11398", "Recurso em sentido estrito/Recurso ex officio", "processo criminal"),
    ("420", "Embargos de Declaração Criminal", "processo criminal"),
    ("426", "Recurso em Sentido Estrito", "processo criminal"),
    ("417", "Apelação Criminal", "processo criminal"),
    ("1729", "Agravo Interno Criminal", "processo criminal"),
    ("416", "Apelação em Mandado de Segurança", "processo criminal"),
    ("418", "Carta Testemunhável", "processo criminal"),
    ("419", "Correição Parcial Criminal", "processo criminal"),
    ("421", "Embargos Infringentes e de Nulidade", "recursos-embargos infringentes e de nulidade"),
    ("427", "Remessa Necessária Criminal", "processo criminal"),
    ("428", "Revisão Criminal", "processo criminal"),
    ("316", "Questões e Processos Incidentes", "processo criminal"),
    ("326", "Restituição de Coisas Apreendidas", "processo criminal"),
    ("327", "Embargos de Terceiro", "processo criminal"),
    ("331", "Incidentes", "processo criminal"),
    ("12077", "Homologação em Acordo de Colaboração Premiada", "processo criminal"),
    ("332", "Incidente de Falsidade", "processo criminal"),
    ("333", "Insanidade Mental do Acusado", "processo criminal"),
    ("1178", "Incidente de Arguição de Inconstitucionalidade Criminal", "processo criminal"),
    ("325", "Conflito de Jurisdição", "processo criminal"),
    ("432", "Desaforamento de Julgamento", "processo criminal"),
    ("433", "Incidente de Uniformização de Jurisprudência", "processo criminal"),
    ("317", "Exceções", "processo criminal"),
    ("318", "Exceção de Suspeição", "processo criminal"),
    ("319", "Exceção de Incompetência de Juízo", "processo criminal"),
    ("320", "Exceção de Litispendência", "processo criminal"),
    ("322", "Exceção de Coisa Julgada", "processo criminal"),
    ("323", "Exceção de Impedimento", "processo criminal"),
    ("324", "Exceção da Verdade", "processo criminal"),
    ("328", "Medidas Assecuratórias", "processo criminal"),
    ("330", "Arresto / Hipoteca Legal", "processo criminal"),
    ("269", "Medidas Preparatórias", "processo criminal"),
    ("274", "Interpelações", "processo criminal"),
    ("275", "Notificação para Explicações", "processo criminal"),
    ("2", "PROCESSO CÍVEL E DO TRABALHO", "processo civel e do trabalho"),
    ("12133", "Tutela Provisória de Urgência e Tutela Provisória de Evidência", "processo civel e do trabalho"),
    ("12134", "Tutela Cautelar Antecedente", "processo civel e do trabalho"),
    ("12135", "Tutela Antecipada Antecedente", "processo civel e do trabalho"),
    ("50000", "Reclamação", "processo civel e do trabalho"),
    ("1106", "Processo de Conhecimento", "processo civel e do trabalho"),
    ("155", "Procedimento de Cumprimento de Sentença/Decisão", "processo civel e do trabalho"),
    ("15160", "Cumprimento de Sentença de Ações Coletivas", "processo civel e do trabalho"),
    ("229", "Impugnação ao Cumprimento de Sentença", "processo civel e do trabalho"),
    ("156", "Cumprimento de sentença", "processo civel e do trabalho"),
    ("157", "Cumprimento Provisório de Sentença", "processo civel e do trabalho"),
    ("1107", "Procedimento de Conhecimento", "processo civel e do trabalho"),
    ("7", "Procedimento Comum Cível", "procedimento de conhecimento-procedimento comum civel"),
    ("26", "Procedimentos Especiais", "processo civel e do trabalho"),
    ("62", "Procedimentos Regidos por Outros Códigos, Leis Esparsas e Regimentos", "processo civel e do trabalho"),
    ("11556", "Suspensão de Segurança Cível", "processo civel e do trabalho"),
    ("11555", "Suspensão de Liminar e de Sentença", "processo civel e do trabalho"),
    ("244", "Reclamação", "procedimentos regidos por outros codigos, leis esparsas e regimentos-reclamacao"),
    ("145", "Suspensão de Execução de Sentença", "processo civel e do trabalho"),
    ("144", "Suspensão de Liminar ou Antecipação de Tutela", "procedimentos regidos por outros codigos, leis esparsas e regimentos-suspensao de liminar ou antecipacao de tutela"),
    ("1296", "Declaratória de Constitucionalidade", "processo civel e do trabalho"),
    ("95", "Direta de Inconstitucionalidade", "processo civel e do trabalho"),
    ("1297", "Intervenção em Município", "processo civel e do trabalho"),
    ("65", "Ação Civil Pública Cível", "processo civel e do trabalho"),
    ("66", "Ação Popular", "processo civel e do trabalho"),
    ("64", "Ação Civil de Improbidade Administrativa", "processo civel e do trabalho"),
    ("110", "Habeas Data", "processo civel e do trabalho"),
    ("118", "Mandado de Injunção", "processo civel e do trabalho"),
    ("119", "Mandado de Segurança Coletivo", "processo civel e do trabalho"),
    ("120", "Mandado de Segurança Cível", "processo civel e do trabalho"),
    ("1269", "Habeas Corpus Cível", "processo civel e do trabalho"),
    ("27", "Procedimentos Especiais de Jurisdição Contenciosa", "processo civel e do trabalho"),
    ("12375", "Reclamação", "processo civel e do trabalho"),
    ("47", "Ação Rescisória", "processo civel e do trabalho"),
    ("37", "Embargos de Terceiro Cível", "processo civel e do trabalho"),
    ("38", "Habilitação", "processo civel e do trabalho"),
    ("46", "Restauração de Autos", "processo civel e do trabalho"),
    ("1067", "Procedimentos Trabalhistas", "processo civel e do trabalho"),
    ("988", "Dissídio Coletivo de Greve", "processo civel e do trabalho"),
    ("175", "Processo Cautelar", "processo civel e do trabalho"),
    ("1289", "Outras medidas provisionais", "processo civel e do trabalho"),
    ("1726", "Interpelação", "processo civel e do trabalho"),
    ("178", "Arresto", "processo civel e do trabalho"),
    ("179", "Arrolamento de Bens", "processo civel e do trabalho"),
    ("180", "Atentado", "processo civel e do trabalho"),
    ("181", "Busca e Apreensão", "processo civel e do trabalho"),
    ("182", "Caução", "processo civel e do trabalho"),
    ("183", "Cautelar Inominada", "processo civel e do trabalho"),
    ("190", "Justificação", "processo civel e do trabalho"),
    ("193", "Produção Antecipada da Prova", "processo civel e do trabalho"),
    ("196", "Seqüestro", "processo civel e do trabalho"),
    ("12083", "Tutela Antecipada Antecedente", "tutela antecipada antecedente"),
    ("12084", "Tutela Cautelar Antecedente", "processo civel e do trabalho"),
    ("197", "Recursos", "processo civel e do trabalho"),
    ("460", "Recurso Inominado Cível", "processo civel e do trabalho"),
    ("199", "Remessa Necessária Cível", "processo civel e do trabalho"),
    ("198", "Apelação Cível", "processo civel e do trabalho"),
    ("1728", "Apelação / Remessa Necessária", "processo civel e do trabalho"),
    ("10942", "Correição Parcial Cível", "processo civel e do trabalho"),
    ("207", "Embargos", "processo civel e do trabalho"),
    ("208", "Embargos Infringentes", "processo civel e do trabalho"),
    ("1689", "Embargos de Declaração Cível", "processo civel e do trabalho"),
    ("200", "Agravos", "processo civel e do trabalho"),
    ("1208", "Agravo Interno Cível", "processo civel e do trabalho"),
    ("203", "Agravo de Instrumento em Recurso Especial", "processo civel e do trabalho"),
    ("206", "Agravo Regimental Cível", "processo civel e do trabalho"),
    ("202", "Agravo de Instrumento", "processo civel e do trabalho"),
    ("204", "Agravo de Instrumento em Recurso Extraordinário", "processo civel e do trabalho"),
    ("214", "Outros Procedimentos", "processo civel e do trabalho"),
    ("237", "Atos e expedientes", "processo civel e do trabalho"),
    ("12357", "Pedido de Efeito Suspensivo à Apelação", "pedido de efeito suspensivo a apelacao"),
    ("241", "Petição Cível", "processo civel e do trabalho"),
    ("215", "Incidentes", "processo civel e do trabalho"),
    ("12085", "Incidente de Resolução de Demandas Repetitivas", "processo civel e do trabalho"),
    ("12087", "Incidente de Assunção de Competência", "processo civel e do trabalho"),
    ("12080", "Incidente de Impedimento Cível", "processo civel e do trabalho"),
    ("12081", "Incidente de Suspeição Cível", "processo civel e do trabalho"),
    ("218", "Assistência Judiciária", "processo civel e do trabalho"),
    ("228", "Exibição de Documento ou Coisa Cível", "processo civel e do trabalho"),
    ("230", "Impugnação ao Pedido de Assistência Litisconsorcial ou Simples", "processo civel e do trabalho"),
    ("231", "Impugnação ao Valor da Causa Cível", "processo civel e do trabalho"),
    ("232", "Incidente de Falsidade", "processo civel e do trabalho"),
    ("216", "Incidente De Arguição de Inconstitucionalidade Cível", "processo civel e do trabalho"),
    ("221", "Conflito de competência cível", "processo civel e do trabalho"),
    ("233", "Incidente de Uniformização de Jurisprudência", "processo civel e do trabalho"),
    ("457", "Pedido de Uniformização de Interpretação de Lei Cível", "processo civel e do trabalho"),
    ("1702", "Impugnação de Assistência Judiciária", "processo civel e do trabalho"),
    ("236", "Oposição", "processo civel e do trabalho"),
    ("12119", "Incidente de Desconsideração de Personalidade Jurídica", "incidentes-incidente de desconsideracao de personalidade juridica"),
    ("224", "Exceções", "processo civel e do trabalho"),
    ("1230", "Exceção de Impedimento", "processo civel e do trabalho"),
    ("1231", "Exceção de Suspeição", "processo civel e do trabalho"),
    ("1232", "Exceção de Incompetência", "processo civel e do trabalho"),
    ("158", "Processo de Execução", "processo civel e do trabalho"),
    ("169", "Embargos", "processo civel e do trabalho"),
    ("171", "Embargos à Arrematação", "processo civel e do trabalho"),
    ("172", "Embargos à Execução", "processo civel e do trabalho"),
    ("1198", "PROCEDIMENTOS ADMINISTRATIVOS", "procedimentos administrativos"),
    ("88", "Correição Parcial ou Reclamação Correicional", "procedimentos administrativos-correicao parcial ou reclamacao correicional"),
    ("1304", "Inspeção", "procedimentos administrativos"),
    ("1299", "Recurso Administrativo", "procedimentos administrativos"),
    ("1306", "Recurso em Processo Administrativo Disciplinar em face de Servidor", "procedimentos administrativos"),
    ("256", "Representação por Excesso de Prazo", "procedimentos administrativos"),
    ("1298", "Processo Administrativo", "procedimentos administrativos"),
    ("1301", "Reclamação Disciplinar", "procedimentos administrativos-reclamacao disciplinar"),
    ("1308", "Sindicância", "procedimentos administrativos-sindicancia"),
    ("1199", "Pedido de Providências", "procedimentos administrativos-pedido de providencias"),
    ("99999999", "CLASSES ANTIGAS DO SAJ", "classes antigas do saj"),
    ("10000000", "Feito não Especificado", "classes antigas do saj"),
    ("547", "JUIZADOS DA INFÂNCIA E DA JUVENTUDE", "juizados da infancia e da juventude"),
    ("1385", "Seção Cível", "secao civel"),
    ("11026", "Petição Infância e Juventude Cível", "juizados da infancia e da juventude"),
    ("10969", "Incidentes", "juizados da infancia e da juventude"),
    ("10970", "Conflito de Competência Infância e Juventude", "juizados da infancia e da juventude"),
    ("10972", "Exibição de Documento ou Coisa Infância e Juventude", "juizados da infancia e da juventude"),
    ("10971", "Exceções", "juizados da infancia e da juventude"),
    ("10975", "Exceção de Impedimento Infância e Juventude", "juizados da infancia e da juventude"),
    ("10976", "Exceção de Incompetência Infância e Juventude", "juizados da infancia e da juventude"),
    ("10977", "Exceção de Suspeição Infância e Juventude", "juizados da infancia e da juventude"),
    ("1459", "Seção Infracional", "juizados da infancia e da juventude"),
    ("10979", "Petição Infracional", "juizados da infancia e da juventude"),
    ("1691", "Mandado de Segurança Infância e Juventude", "juizados da infancia e da juventude"),
    ("12227", "Interpelação", "procedimentos especiais de jurisdicao voluntaria-interpelacao"),
)


def resolve_classe(value: str) -> tuple[str, str]:
    """Devolve o código do e-SAJ e o nome oficial.

    Aceita o código, o nome e um nome com erro pequeno de digitação.
    Vazio quando a consulta não filtra classe.
    """
    text = " ".join(value.strip().strip(".,;:").split())
    if not text:
        return "", ""
    if text.isdigit():
        for code, name, _ramo in CLASSES:
            if code == text:
                return code, name
        return text, ""
    folded = _fold(text)
    exact = [item for item in CLASSES if _fold(item[1]) == folded]
    chosen = _one(text, exact)
    if chosen:
        return chosen
    contained = [
        item
        for item in CLASSES
        if len(_fold(item[1])) >= 8 and _has_phrase(folded, _fold(item[1]))
    ]
    chosen = _one(text, _longest(contained))
    if chosen:
        return chosen
    if " " in folded:
        prefixes = [item for item in CLASSES if _fold(item[1]).startswith(folded)]
        chosen = _one(text, prefixes)
        if chosen:
            return chosen
    typos = _close_names(folded)
    chosen = _one(text, typos)
    if chosen:
        return chosen
    from tjsp_cjsg.dominio.erros import SearchError

    raise SearchError(f"Não encontrei a classe {text} no e-SAJ.")


def _one(text: str, items: list[tuple[str, str, str]]) -> tuple[str, str] | None:
    if len(items) == 1:
        return items[0][0], items[0][1]
    if len(items) > 1:
        _ambiguous(text, items)
    return None


def _longest(items: list[tuple[str, str, str]]) -> list[tuple[str, str, str]]:
    if not items:
        return []
    size = max(len(_fold(item[1])) for item in items)
    return [item for item in items if len(_fold(item[1])) == size]


def _close_names(folded: str) -> list[tuple[str, str, str]]:
    found: list[tuple[int, tuple[str, str, str]]] = []
    for item in CLASSES:
        name = _fold(item[1])
        if abs(len(name) - len(folded)) > 2:
            continue
        distance = _distance(folded, name)
        if distance <= 2:
            found.append((distance, item))
    if not found:
        return []
    best = min(distance for distance, _item in found)
    return [item for distance, item in found if distance == best]


def _ambiguous(text: str, items: list[tuple[str, str, str]]) -> None:
    from tjsp_cjsg.dominio.erros import SearchError

    shown = items[:8]
    options = "; ".join(f"{name} ({code}), em {ramo}" for code, name, ramo in shown)
    more = ""
    if len(items) > len(shown):
        more = f" e mais {len(items) - len(shown)}"
    raise SearchError(
        f"Há mais de uma classe com o nome {text}: {options}{more}. Informe o código."
    )


def _has_phrase(text: str, phrase: str) -> bool:
    return f" {phrase} " in f" {text} "


def _fold(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text)
    without_marks = "".join(char for char in normalized if not unicodedata.combining(char))
    return without_marks.lower()


def _distance(left: str, right: str) -> int:
    prev = list(range(len(right) + 1))
    for i, char in enumerate(left, 1):
        current = [i]
        for j, other in enumerate(right, 1):
            current.append(
                min(
                    prev[j] + 1,
                    current[j - 1] + 1,
                    prev[j - 1] + (char != other),
                )
            )
        prev = current
    return prev[-1]


# Classes recursais da Justiça do Trabalho que não estão no catálogo do e-SAJ do TJSP.
# Dissídio coletivo fica de fora: na conversa ele é tema.
CLASSES_DO_TRABALHO = (
    "Recurso Ordinário",
    "Agravo de Petição",
    "Agravo de Instrumento",
    "Embargos de Declaração",
    "Mandado de Segurança",
    "Ação Rescisória",
    "Agravo Regimental",
    "Agravo Interno",
    "Conflito de Competência",
    "Habeas Corpus",
)


def classe_da_corte(texto: str, tribunal: str = "TJSP") -> str:
    """O nome da classe dita na frase, ou vazio. No TJSP só vale o catálogo do e-SAJ, que vira código na busca."""
    from tjsp_cjsg.dominio.erros import SearchError

    fora_do_tjsp = (tribunal or "TJSP") != "TJSP"
    if fora_do_tjsp:
        trabalhista = _classe_do_trabalho(texto)
        if trabalhista:
            return trabalhista
    do_catalogo = _classe_do_catalogo(texto)
    if do_catalogo:
        return do_catalogo
    try:
        _codigo, nome = resolve_classe(texto)
    except SearchError:
        return ""
    if fora_do_tjsp:
        # Fora do TJSP a classe vira termo; prefixo e erro de digitação trocariam um tema por outra classe.
        dito = _fold(" ".join(texto.split()))
        if _fold(nome) != dito and not _has_phrase(dito, _fold(nome)):
            return ""
    return nome


_LIGACAO = {"de", "da", "do", "das", "dos", "em", "e"}


def _sem_ligacao(texto: str) -> str:
    """A leitura da frase tira as palavras de ligação: agravo de petição chega como agravo petição."""
    return " ".join(palavra for palavra in _fold(texto).split() if palavra not in _LIGACAO)


_ROTULO = re.compile(r"^(?:(?:so|apenas|somente|na|a|da)\s+)*classes?\s+")


def _dito(texto: str) -> str:
    """A frase sem palavras de ligação e sem o rótulo: classe embargos de declaração chega como embargos declaracao."""
    return _ROTULO.sub("", _sem_ligacao(texto.strip().strip(".,;:")))


def _classe_do_catalogo(texto: str) -> str:
    """O nome no catálogo do e-SAJ, quando um único código corresponde à frase."""
    dito = _dito(texto)
    if not dito:
        return ""
    iguais = [item for item in CLASSES if _sem_ligacao(item[1]) == dito]
    if len(iguais) == 1:
        return iguais[0][1]
    if iguais:
        return ""
    contidas = [item for item in CLASSES if len(item[1]) >= 8 and _has_phrase(dito, _sem_ligacao(item[1]))]
    contidas = _longest(contidas)
    return contidas[0][1] if len(contidas) == 1 else ""


def _classe_do_trabalho(texto: str) -> str:
    dito = _dito(texto)
    if not dito:
        return ""
    for nome in CLASSES_DO_TRABALHO:
        if _sem_ligacao(nome) == dito:
            return nome
    contidas = [nome for nome in CLASSES_DO_TRABALHO if _has_phrase(dito, _sem_ligacao(nome))]
    if contidas:
        return max(contidas, key=len)
    proximas = [nome for nome in CLASSES_DO_TRABALHO if len(nome) >= 10 and _distance(dito, _sem_ligacao(nome)) <= 2]
    return proximas[0] if len(proximas) == 1 else ""
