"""O fio da conversa: o que a pessoa já pediu, a corte da última pergunta e o pedido que vai ao agente."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from tjsp_cjsg.composicao import casos
from tjsp_cjsg.dominio.entidade.corte import codigo_tribunal
from tjsp_cjsg.dominio.entidade.linguagem import ementa_do_fio, entender, tema_dito
from tjsp_cjsg.infra.busca.classes_da_corte import classe_da_corte


def _hoje() -> str:
    return data_de_hoje().strftime("%d/%m/%Y")


def data_de_hoje():
    return datetime.now(ZoneInfo("America/Sao_Paulo")).date()


def filtros_do_fio(email: str, conversation_id: str) -> tuple[dict[str, str], bool, str, str]:
    conversa = casos.buscar_conversa()
    filtros = conversa.filtros(email, conversation_id)
    hoje = data_de_hoje()
    frases = []
    seguinte = False
    mensagens = conversa.executar(email, conversation_id)["mensagens"]
    corte_anterior = _corte_do_fio(mensagens)
    for mensagem in mensagens:
        if mensagem.get("papel") != "user":
            seguinte = True
            continue
        texto = str(mensagem.get("texto") or "")
        dito = tema_dito(texto, hoje)
        if dito and nome_de_classe(dito, _corte_da_mensagem(mensagem)):
            continue
        frases.append(texto)
    ementa = ementa_do_fio(frases, filtros.get("ementa", ""), hoje)
    if ementa:
        filtros = {**filtros, "ementa": ementa}
    return filtros, seguinte, _linhas_do_fio(mensagens), corte_anterior


def _corte_do_fio(mensagens: list[dict]) -> str:
    for mensagem in reversed(mensagens):
        if mensagem.get("papel") == "user":
            return _corte_da_mensagem(mensagem)
    return ""


def _corte_da_mensagem(mensagem: dict) -> str:
    codigo = str(mensagem.get("tribunal") or "").strip()
    if not codigo:
        return "TJSP"
    try:
        return codigo_tribunal(codigo)
    except KeyError:
        return "TJSP"


def filtros_da_corte(filtros: dict[str, str], tribunal: str) -> dict[str, str]:
    """A classe segue para a corte nova se ela existir lá. A exclusão de classe é do e-SAJ do TJSP."""
    if tribunal == "TJSP":
        mantidos = dict(filtros)
        if mantidos.get("classe") and not nome_de_classe(mantidos["classe"], tribunal):
            mantidos.pop("classe")
        return mantidos
    mantidos = {chave: valor for chave, valor in filtros.items() if chave != "excluir_classe"}
    if mantidos.get("classe") and not nome_de_classe(mantidos["classe"], tribunal):
        mantidos.pop("classe")
    return mantidos


def nome_de_classe(texto: str, tribunal: str = "TJSP") -> str:
    return classe_da_corte(texto, tribunal)


def ler_pergunta(pergunta: str, filtros: dict[str, str], tribunal: str = "") -> dict[str, str] | None:
    leitura = entender(pergunta, filtros, data_de_hoje())
    if leitura is None:
        return None
    if leitura.get("excluir_classe"):
        nome = nome_de_classe(leitura["excluir_classe"]) if (tribunal or "TJSP") == "TJSP" else ""
        if nome:
            leitura["excluir_classe"] = nome
            leitura["classe"] = ""
        else:
            termo = leitura.pop("excluir_classe")
            base = leitura.get("ementa") or ""
            if not base:
                return None
            leitura["ementa"] = f"{base} NÃO {termo}"
            leitura["classe"] = ""
    leitura = _classe_no_lugar_do_tema(leitura, filtros, tribunal)
    if leitura and leitura.get("classe"):
        leitura.pop("excluir_classe", None)
    return leitura


def _classe_no_lugar_do_tema(
    leitura: dict[str, str],
    filtros: dict[str, str],
    tribunal: str = "",
) -> dict[str, str] | None:
    tema = leitura.get("tema") or ""
    if (tribunal or "TJSP") != "TJSP":
        leitura.pop("excluir_classe", None)
        if leitura.get("classe") and not nome_de_classe(leitura["classe"], tribunal):
            leitura.pop("classe")
    if not tema or tema != leitura.get("ementa"):
        leitura.pop("tema", None)
        return leitura
    nome = nome_de_classe(tema, tribunal)
    if not nome:
        leitura.pop("tema", None)
        return leitura
    if not any((filtros.get("ementa"), filtros.get("livre"), filtros.get("processo"))):
        leitura["classe"] = nome
        leitura["ementa"] = ""
        leitura.pop("tema", None)
        return leitura
    leitura["classe"] = nome
    leitura["ementa"] = filtros.get("ementa", "")
    leitura["livre"] = filtros.get("livre", "")
    leitura["processo"] = filtros.get("processo", "")
    leitura.pop("tema", None)
    return leitura


def pedido_com_recorte(filtros: dict[str, str], pergunta: str, fio: str = "") -> str:
    hoje = f"Hoje é {_hoje()}."
    bloco = ""
    if fio:
        bloco = (
            "O fio inteiro desta conversa, da primeira mensagem até a anterior, está abaixo. "
            "Use esse fio, e não só a mensagem anterior. "
            "Sem filtro de data, ignora a data, sem período, tira a data ou qualquer data "
            "deixa inicio e fim vazios e mantém a ementa do fio.\n\n"
            f"{fio}\n\n"
        )
    if not filtros:
        miolo = f"{bloco}{pergunta}" if pergunta or bloco else ""
        return f"{hoje}\n\n{miolo}" if miolo else hoje
    campos = "; ".join(f"{chave}={valor}" for chave, valor in filtros.items())
    return (
        f"{hoje} A pessoa continua a mesma consulta. Repita estes filtros e mude só o recorte: {campos}. "
        "Semana passada, mês passado, ontem, hoje, um ano e um intervalo de datas vão em inicio e fim, "
        "no formato DD/MM/AAAA, as duas datas. Um ano, sem um número, vai da mesma data no ano anterior até hoje. "
        "Em 2024, use 01/01 e 31/12 desse ano. Não mantenha o período antigo e não coloque o ano em ementa nem em livre. "
        "Se ela disser qual é o termo, a ementa passa a ser só esse termo. "
        "Sem filtro de data, ignora a data, sem período, tira a data ou qualquer data deixa inicio e fim vazios. "
        "A página volta a 1. Só use outra página se a pessoa pedir a próxima. "
        "Ou e não na frase viram OU e NÃO na ementa. O e-SAJ aplica esses operadores. "
        "Qualquer classe, menos uma classe, exceto uma classe ou sem uma classe deixa o campo classe vazio. "
        "A classe citada depois de menos ou exceto não entra no campo classe. "
        "Se ela mudar o assunto, comece outra consulta.\n\n"
        f"{bloco}{pergunta}"
    )


def _linhas_do_fio(mensagens: list[dict]) -> str:
    """O que a pessoa escreveu e a consulta de cada resposta, sem reenviar a ementa do julgado."""
    linhas = []
    for mensagem in mensagens:
        bruto = str(mensagem.get("texto") or "")
        texto = " ".join(bruto.split())
        if not texto:
            continue
        if mensagem.get("papel") == "user":
            linhas.append(f"Pessoa: {texto[:800]}")
            continue
        resumo = _resumo_da_resposta(bruto)
        if resumo:
            linhas.append(f"Resposta: {resumo}")
    fio = "\n".join(linhas)
    if len(fio) <= 8000:
        return fio
    return fio[-8000:]


def _resumo_da_resposta(texto: str) -> str:
    consulta = ""
    for linha in texto.splitlines():
        limpa = " ".join(linha.split())
        if limpa.lower().startswith("consulta no "):
            consulta = limpa
            break
    bruto = consulta or " ".join(texto.split())
    for marca in ("Processo:", "Ementa:"):
        indice = bruto.find(marca)
        if indice > 0:
            bruto = bruto[:indice]
    bruto = bruto.strip()
    if not bruto or bruto.lower().startswith(("processo:", "ementa:")):
        return ""
    return bruto[:240]
