import { useCallback, useEffect, useRef, useState } from "react";
import { api, type Conversa, type ConversaAberta } from "../api";
import { gravarCache, lerCache, revalidar } from "../cache";
import { falhar } from "./apoio";

/** A lista volta ao servidor quando a aba retorna depois deste tempo. */
const REVALIDAR_LISTA = 30_000;

export type Lista = ReturnType<typeof useLista>;

/** A lista de conversas ou de arquivadas, com a cópia guardada na aba. */
export function useLista(email: string, onUnauthorized: () => void, setErro: (texto: string) => void) {
  const [conversas, setConversas] = useState<Conversa[]>([]);
  const [arquivadas, setArquivadas] = useState(false);
  const [carregando, setCarregando] = useState(true);
  const [versaoLista, setVersaoLista] = useState(0);
  const listaArquivo = useRef(false);
  const apagando = useRef(new Set<string>());
  const ultimaLista = useRef(0);
  listaArquivo.current = arquivadas;

  const chaveLista = useCallback(
    (arquivada: boolean) => `${email}:lista:${arquivada ? "arquivadas" : "conversas"}`,
    [email],
  );
  const chaveConversa = useCallback((id: string) => `${email}:conversa:${id}`, [email]);

  // A lista guardada aparece na hora. A resposta do servidor substitui a cópia quando chega.
  useEffect(() => {
    let ativo = true;
    const chave = chaveLista(arquivadas);
    const guardada = lerCache<Conversa[]>(chave);
    if (guardada) {
      setConversas(guardada.filter((item) => !apagando.current.has(item.id)));
      setCarregando(false);
    } else {
      setCarregando(true);
    }
    const caminho = arquivadas ? "/conversations/arquivadas" : "/conversations";
    ultimaLista.current = Date.now();
    revalidar(chave, () => api<{ conversas: Conversa[] }>(caminho).then((payload) => payload.conversas))
      .then((lista) => {
        if (ativo) {
          setConversas(lista.filter((item) => !apagando.current.has(item.id)));
        }
      })
      .catch((error) => {
        if (ativo && !guardada) {
          falhar(error, onUnauthorized, setErro);
        }
      })
      .finally(() => {
        if (ativo) {
          setCarregando(false);
        }
      });
    return () => {
      ativo = false;
    };
  }, [arquivadas, onUnauthorized, chaveLista, versaoLista, setErro]);

  useEffect(() => {
    const voltar = () => {
      if (document.visibilityState === "visible" && Date.now() - ultimaLista.current > REVALIDAR_LISTA) {
        setVersaoLista((versao) => versao + 1);
      }
    };
    document.addEventListener("visibilitychange", voltar);
    window.addEventListener("focus", voltar);
    return () => {
      document.removeEventListener("visibilitychange", voltar);
      window.removeEventListener("focus", voltar);
    };
  }, []);

  /** Muda a lista na tela e a cópia guardada dessa mesma lista. */
  function mexerNaLista(mudar: (atual: Conversa[]) => Conversa[], arquivada = listaArquivo.current) {
    if (listaArquivo.current === arquivada) {
      setConversas((atual) => {
        const seguinte = mudar(atual);
        gravarCache(chaveLista(arquivada), seguinte);
        return seguinte;
      });
      return;
    }
    const guardada = lerCache<Conversa[]>(chaveLista(arquivada));
    if (guardada) {
      gravarCache(chaveLista(arquivada), mudar(guardada));
    }
  }

  function precarregar(id: string) {
    if (lerCache(chaveConversa(id)) !== undefined) {
      return;
    }
    revalidar(chaveConversa(id), () => api<ConversaAberta>(`/conversations/${id}`)).catch(() => undefined);
  }

  /** A conversa sobe para o topo com a pergunta como prévia, antes da resposta chegar. */
  function lembrarEnvio(id: string, texto: string) {
    const previa = texto || "Arquivo anexado";
    mexerNaLista((current) => {
      const anterior = current.find((item) => item.id === id);
      const item: Conversa = {
        id,
        titulo: anterior && anterior.titulo !== "Nova conversa" ? anterior.titulo : previa.slice(0, 80),
        previa,
        atualizado: "agora",
        arquivada: anterior?.arquivada,
      };
      return [item, ...current.filter((conversa) => conversa.id !== id)];
    });
  }

  return {
    conversas,
    arquivadas,
    mostrarLista: setArquivadas,
    carregando,
    apagando,
    chaveLista,
    chaveConversa,
    mexerNaLista,
    precarregar,
    lembrarEnvio,
  };
}
