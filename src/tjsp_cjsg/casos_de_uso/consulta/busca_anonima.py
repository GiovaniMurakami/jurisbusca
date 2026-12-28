"""Uma busca pública sem login: 1 consulta real concluída por IP/sessão na janela."""

from __future__ import annotations

import hashlib
import re
import time

from tjsp_cjsg.casos_de_uso.consulta.busca_real import AVISO_SEM_COBRANCA, eh_busca_real
from tjsp_cjsg.casos_de_uso.consulta.contexto import montar_desfecho
from tjsp_cjsg.dominio.entidade.corte import codigo_tribunal
from tjsp_cjsg.dominio.erros import AuthError, SearchError
from tjsp_cjsg.dominio.gateway.repositorio import Store
from tjsp_cjsg.infra.api.filtro import tem_busca
from tjsp_cjsg.infra.api.fio import ler_pergunta
from tjsp_cjsg.infra.api.leitura import resposta_lida
from tjsp_cjsg.infra.busca.pesquisa import SearchParams, search
from tjsp_cjsg.infra.busca.sinal import tipo_da_falha

# Uma busca real por dia; o TTL cobre a janela.
JANELA = 24 * 60 * 60
LIMITE_TENTATIVAS = 12
_PREFIXO_CORTE = re.compile(
    r"^\s*(TJ[A-Z]{2}|TRT-?\d{1,2}|TRT\s*\d{1,2})\s*[—\-–:]\s*",
    re.IGNORECASE,
)


class BuscaAnonima:
    def __init__(self, repositorio: Store) -> None:
        self.repositorio = repositorio

    @staticmethod
    def criar(repositorio: Store) -> "BuscaAnonima":
        return BuscaAnonima(repositorio)

    def executar(self, pergunta: str, *, tribunal: str, ip: str, sessao: str) -> dict:
        chave = self._chave(ip, sessao)
        self._reservar_tentativa(chave)
        if self._ja_consumiu(chave):
            raise AuthError(
                "Você já usou a busca gratuita sem conta. Crie uma conta grátis ou ative o 1º mês com 90% OFF.",
                402,
            )
        corte, tema = self._cortar(pergunta, tribunal)
        leitura = ler_pergunta(tema, {}, corte) or {}
        if not tem_busca(leitura) and self._tem_tema(tema):
            leitura = {"ementa": self._ementa_curta(tema)}
        if not tem_busca(leitura) or not self._tem_tema(" ".join(leitura.values())):
            return {
                "consumiu": False,
                "precisaRefinar": True,
                "tribunal": corte,
                "texto": (
                    "Para pesquisar sem conta, diga o tema com algumas palavras "
                    "(por exemplo: dano moral atraso de voo). "
                    f"{AVISO_SEM_COBRANCA}"
                ),
                "decisoes": [],
                "total": 0,
            }
        busca, texto, decisoes = self._consultar(leitura, corte)
        consumiu = eh_busca_real(busca)
        if consumiu:
            self._marcar_consumo(chave)
        if not consumiu:
            texto = f"{texto}\n\n{AVISO_SEM_COBRANCA}".strip()
        return {
            "consumiu": consumiu,
            "precisaRefinar": not consumiu,
            "tribunal": corte,
            "texto": texto,
            "decisoes": decisoes[:3],
            "total": int(busca.get("total") or len(decisoes) or 0),
            "status": str(busca.get("status") or ""),
        }

    def _consultar(self, leitura: dict[str, str], corte: str) -> tuple[dict, str, list[dict]]:
        pedido = SearchParams(
            ementa=leitura.get("ementa", ""),
            livre=leitura.get("livre", ""),
            processo=leitura.get("processo", ""),
            classe="" if "excluir_classe" in leitura else leitura.get("classe", ""),
            inicio=leitura.get("inicio", ""),
            fim=leitura.get("fim", ""),
            pagina=1,
            tribunal=corte,
        )
        try:
            consulta = search(pedido)
        except SearchError as exc:
            return montar_desfecho(corte, "erro", erro=tipo_da_falha(str(exc))), str(exc), []
        total = consulta.get("total")
        tem_decisao = bool(consulta.get("decisoes")) or (isinstance(total, int) and total > 0)
        busca = montar_desfecho(
            corte,
            "ok" if tem_decisao else "vazia",
            total=int(total) if isinstance(total, int) else len(consulta.get("decisoes") or []),
            classe=leitura.get("classe", ""),
            ampla=bool(consulta.get("busca_ampla")),
        )
        texto = resposta_lida(consulta, leitura)
        decisoes = [
            {
                "processo": str(item.get("processo") or ""),
                "classe": str(item.get("classe") or ""),
                "relator": str(item.get("relator") or ""),
                "orgao": str(item.get("orgao_julgador") or item.get("orgao") or ""),
                "data": str(item.get("data_julgamento") or item.get("data") or ""),
                "ementa": str(item.get("ementa") or ""),
                "link": str(item.get("link") or ""),
            }
            for item in (consulta.get("decisoes") or [])
            if isinstance(item, dict)
        ]
        return busca, texto, decisoes

    def _cortar(self, pergunta: str, tribunal: str) -> tuple[str, str]:
        texto = pergunta.strip()
        match = _PREFIXO_CORTE.match(texto)
        if match:
            bruto = match.group(1).upper().replace(" ", "").replace("-", "")
            try:
                if bruto.startswith("TRT") and bruto[3:].isdigit():
                    bruto = f"TRT{int(bruto[3:])}"
                return codigo_tribunal(bruto), texto[match.end() :].strip()
            except KeyError:
                pass
        if tribunal:
            return tribunal, texto
        return "TJSP", texto

    def _ementa_curta(self, tema: str) -> str:
        palavras = [p for p in re.split(r"\s+", tema.strip()) if p]
        return " ".join(palavras[:6])

    def _tem_tema(self, texto: str) -> bool:
        return bool(re.search(r"[A-Za-zÀ-ÿ]{3,}", texto or ""))

    def _chave(self, ip: str, sessao: str) -> str:
        base = f"{(ip or 'desconhecido').strip().lower()}|{(sessao or '').strip().lower()}"
        return hashlib.sha256(base.encode()).hexdigest()[:40]

    def _ja_consumiu(self, chave: str) -> bool:
        item = self.repositorio.get(f"ANON#{chave}", "BUSCA")
        if item is None:
            return False
        return int(item.get("expira") or 0) > int(time.time())

    def _marcar_consumo(self, chave: str) -> None:
        agora = int(time.time())
        expira = agora + JANELA
        self.repositorio.put(
            {"pk": f"ANON#{chave}", "sk": "BUSCA", "expira": expira, "ttl": expira, "em": agora}
        )

    def _reservar_tentativa(self, chave: str) -> None:
        """Corta rajadas automatizadas mesmo antes da 1ª busca concluir."""
        agora = int(time.time())
        pk = f"ANON#{chave}"
        item = self.repositorio.get(pk, "TENTATIVA")
        if item is None or int(item.get("expira") or 0) <= agora:
            self.repositorio.put(
                {"pk": pk, "sk": "TENTATIVA", "hits": 1, "expira": agora + JANELA, "ttl": agora + JANELA}
            )
            return
        hits = int(item.get("hits") or 0) + 1
        item["hits"] = hits
        self.repositorio.put(item)
        if hits > LIMITE_TENTATIVAS:
            raise AuthError("Muitas tentativas. Tente novamente mais tarde.", 429)


def buscar_anonima(
    pergunta: str,
    *,
    tribunal: str,
    ip: str,
    sessao: str,
    store: Store,
) -> dict:
    return BuscaAnonima.criar(store).executar(pergunta, tribunal=tribunal, ip=ip, sessao=sessao)
