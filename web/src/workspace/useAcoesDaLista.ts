import { useEffect, useRef, useState } from "react";
import { ApiError, api, type ConversaAberta } from "../api";
import type { useAvisos } from "../Avisos";
import { apagarCache, gravarCache } from "../cache";
import { copiarTexto } from "../citacao";
import { comTransicao } from "../transicao";
import { falhar, resumoDe, type Retirada } from "./apoio";
import type { Lista } from "./useLista";

type Opcoes = {
  lista: Lista;
  aberta: ConversaAberta | null;
  nova: () => void;
  abrir: (id: string) => Promise<void>;
  avisos: ReturnType<typeof useAvisos>;
  setErro: (texto: string) => void;
  onUnauthorized: () => void;
  onLeave: () => void;
};

/** Apagar e arquivar com Desfazer, compartilhar e sair sem perder um apagar pendente. */
export function useAcoesDaLista({ lista, aberta, nova, abrir, avisos, setErro, onUnauthorized, onLeave }: Opcoes) {
  const [copiado, setCopiado] = useState("");
  const [avisoCopia, setAvisoCopia] = useState("");
  const copiaTimer = useRef(0);
  const exclusoes = useRef(new Set<Promise<void>>());
  const { conversas, arquivadas, apagando, chaveLista, chaveConversa, mexerNaLista } = lista;

  useEffect(() => () => window.clearTimeout(copiaTimer.current), []);

  // Um apagar ainda no prazo de desfazer vai ao servidor quando a página fecha.
  const { encerrarTodos } = avisos;
  useEffect(() => {
    window.addEventListener("pagehide", encerrarTodos);
    return () => {
      window.removeEventListener("pagehide", encerrarTodos);
      encerrarTodos();
    };
  }, [encerrarTodos]);

  /** Tira a conversa da lista e guarda o lugar dela para o desfazer. */
  function retirar(id: string): Retirada {
    const indice = conversas.findIndex((item) => item.id === id);
    const item = conversas[indice] ?? (aberta?.id === id ? resumoDe(aberta) : { id, titulo: "Conversa", previa: "", atualizado: "" });
    const retirada = {
      item,
      indice: Math.max(0, indice),
      arquivada: arquivadas,
      aberta: aberta?.id === id ? aberta : null,
    };
    mexerNaLista((atual) => atual.filter((conversa) => conversa.id !== id));
    if (retirada.aberta) {
      comTransicao(nova, "conversa");
    }
    return retirada;
  }

  function devolver({ item, indice, arquivada, aberta: eraAberta }: Retirada) {
    mexerNaLista((atual) => {
      const sem = atual.filter((conversa) => conversa.id !== item.id);
      return [...sem.slice(0, indice), item, ...sem.slice(indice)];
    }, arquivada);
    if (eraAberta) {
      gravarCache(chaveConversa(eraAberta.id), eraAberta);
      void abrir(eraAberta.id);
    }
  }

  function apagar(id: string) {
    if (apagando.current.has(id)) {
      return;
    }
    apagando.current.add(id);
    const retirada = retirar(id);
    avisos.mostrar({
      texto: "Conversa apagada.",
      acao: {
        rotulo: "Desfazer",
        fazer: () => {
          apagando.current.delete(id);
          devolver(retirada);
        },
      },
      aoFechar: () => {
        const pedido = efetivarApagar(id, retirada);
        exclusoes.current.add(pedido);
        void pedido.finally(() => exclusoes.current.delete(pedido));
      },
    });
  }

  async function efetivarApagar(id: string, retirada: Retirada) {
    try {
      await api(`/conversations/${id}`, { method: "DELETE", keepalive: true });
      apagarCache(chaveConversa(id));
      mexerNaLista((atual) => atual.filter((item) => item.id !== id), retirada.arquivada);
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        onUnauthorized();
        return;
      }
      devolver({ ...retirada, aberta: null });
      avisos.mostrar({ texto: "A conversa não foi apagada. Ela voltou para a lista.", tom: "erro" });
    } finally {
      apagando.current.delete(id);
    }
  }

  async function mudarArquivo(id: string) {
    const arquivar = !arquivadas;
    const retirada = retirar(id);
    const pedido = api(`/conversations/${id}/arquivo`, {
      method: "POST",
      body: JSON.stringify({ arquivada: arquivar }),
    });
    apagarCache(chaveLista(arquivar));
    avisos.mostrar({
      texto: arquivar ? "Conversa arquivada." : "Conversa restaurada.",
      acao: {
        rotulo: "Desfazer",
        fazer: () => {
          devolver(retirada);
          void pedido
            .catch(() => undefined)
            .then(() =>
              api(`/conversations/${id}/arquivo`, {
                method: "POST",
                body: JSON.stringify({ arquivada: !arquivar }),
              }),
            )
            .then(() => apagarCache(chaveLista(arquivar)))
            .catch((error) => falhar(error, onUnauthorized, setErro));
        },
      },
    });
    try {
      await pedido;
    } catch (error) {
      devolver(retirada);
      if (error instanceof ApiError && error.status === 401) {
        onUnauthorized();
        return;
      }
      avisos.mostrar({
        texto: arquivar ? "A conversa não foi arquivada." : "A conversa não foi restaurada.",
        tom: "erro",
      });
    }
  }

  async function compartilhar(id: string) {
    try {
      const payload = await api<{ token: string }>(`/conversations/${id}/compartilhar`, { method: "POST" });
      const url = `${window.location.origin}/c/${payload.token}`;
      const copiou = await copiarTexto(url).then(
        () => true,
        () => false,
      );
      window.clearTimeout(copiaTimer.current);
      if (copiou) {
        setCopiado(id);
        avisos.mostrar({ texto: "Link de compartilhamento copiado." });
        copiaTimer.current = window.setTimeout(() => setCopiado(""), 5000);
        return;
      }
      setAvisoCopia(`Não foi possível copiar. Selecione o link: ${url}`);
      avisos.mostrar({ texto: `Não foi possível copiar. O link é ${url}`, duracao: 12000 });
      copiaTimer.current = window.setTimeout(() => setAvisoCopia(""), 12000);
    } catch (error) {
      falhar(error, onUnauthorized, setErro);
    }
  }

  async function sair() {
    avisos.encerrarTodos();
    await Promise.allSettled([...exclusoes.current]);
    await api("/logout", { method: "POST", keepalive: true }).catch(() => undefined);
    onLeave();
  }

  return { copiado, avisoCopia, apagar, mudarArquivo, compartilhar, sair };
}
