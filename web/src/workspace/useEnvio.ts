import { Dispatch, SetStateAction, useRef, useState } from "react";
import { ApiError, api, type Conversa, type ConversaAberta, type Mensagem } from "../api";
import type { useAvisos } from "../Avisos";
import type { Assinatura } from "../billing";
import { apagarCache, gravarCache } from "../cache";
import type { RecortePedido } from "../formatAnswer";
import { tocar } from "../sounds";
import { chaveDaMensagem, falhar, resumoDe } from "./apoio";
import type { Anexo } from "./useAnexo";
import type { Lista } from "./useLista";

type Opcoes = {
  aberta: ConversaAberta | null;
  setAberta: Dispatch<SetStateAction<ConversaAberta | null>>;
  lista: Lista;
  anexo: Anexo;
  tribunal: string;
  assinatura: Assinatura | null | undefined;
  setAssinatura: Dispatch<SetStateAction<Assinatura | null | undefined>>;
  setPergunta: Dispatch<SetStateAction<string>>;
  setErro: (texto: string) => void;
  pararDitado: () => void;
  avisos: ReturnType<typeof useAvisos>;
  onUnauthorized: () => void;
};

export type Envio = ReturnType<typeof useEnvio>;

/** O envio da mensagem: a bolha pendente, o andamento, o Cancelar e a resposta que chega. */
export function useEnvio({
  aberta,
  setAberta,
  lista,
  anexo,
  tribunal,
  assinatura,
  setAssinatura,
  setPergunta,
  setErro,
  pararDitado,
  avisos,
  onUnauthorized,
}: Opcoes) {
  const [enviando, setEnviando] = useState(false);
  const [pendente, setPendente] = useState<Mensagem | null>(null);
  const [destaque, setDestaque] = useState("");
  const [emEnvio, setEmEnvio] = useState<{ conversa: string; envio: string } | null>(null);
  const envioRef = useRef(0);
  const ocupadoRef = useRef(false);
  const cancelarRef = useRef<AbortController | null>(null);
  const { chaveConversa, mexerNaLista } = lista;

  /** Solta a espera desta tela; a resposta de um envio antigo não substitui a conversa aberta. */
  function deixarEnvio() {
    envioRef.current += 1;
    ocupadoRef.current = false;
    setEnviando(false);
    setPendente(null);
    setDestaque("");
  }

  async function enviarTexto(bruto: string, recorte: boolean, pedido?: RecortePedido) {
    const texto = bruto.trim();
    const documento = recorte ? "" : anexo.documento;
    if ((!texto && !documento) || enviando || anexo.extraindo || ocupadoRef.current) {
      return;
    }
    pararDitado();
    if (assinatura === null) {
      setErro("Assine um plano para enviar mensagens.");
      return;
    }
    ocupadoRef.current = true;
    const envio = envioRef.current + 1;
    envioRef.current = envio;
    setEnviando(true);
    setErro("");
    setPergunta("");
    setPendente({
      papel: "user",
      texto: texto || "Arquivo anexado",
      quando: "agora",
      anexo: Boolean(documento),
      tribunal,
    });
    setDestaque("pendente");
    tocar("sai");
    let novaId = "";
    const controle = new AbortController();
    cancelarRef.current = controle;
    try {
      let id = aberta?.id;
      if (!id) {
        const created = await api<Conversa>("/conversations", { method: "POST", signal: controle.signal });
        id = created.id;
        novaId = created.id;
      }
      lista.lembrarEnvio(id, texto);
      const andamento = crypto.randomUUID();
      setEmEnvio({ conversa: id, envio: andamento });
      const saved = await api<ConversaAberta & { consumiuBusca?: boolean }>(`/conversations/${id}/messages`, {
        method: "POST",
        signal: controle.signal,
        body: JSON.stringify({
          pergunta: texto,
          documento,
          tribunal,
          andamento,
          ...(pedido ? { recorte: pedido } : {}),
        }),
      });
      gravarCache(chaveConversa(saved.id), saved);
      mexerNaLista((current) => [resumoDe(saved), ...current.filter((item) => item.id !== saved.id)]);
      if (saved.consumiuBusca !== false) {
        setAssinatura((atual) => (atual ? { ...atual, usadas: atual.usadas + 1 } : atual));
      } else {
        avisos.mostrar({ texto: "Esta interação não consumiu sua busca.", duracao: 4500 });
      }
      if (envioRef.current !== envio) {
        return;
      }
      setAberta(saved);
      setPendente(null);
      setDestaque(chaveDaMensagem(saved.mensagens.length - 1));
      if (!recorte) {
        anexo.limpar();
      }
      tocar("chega");
    } catch (error) {
      if (controle.signal.aborted) {
        if (envioRef.current === envio) {
          setPendente(null);
          setDestaque("");
          setPergunta((atual) => (atual.trim() ? atual : texto));
        }
        const cancelada = novaId || aberta?.id || "";
        if (cancelada) {
          apagarCache(chaveConversa(cancelada));
          acompanharCancelada(cancelada, aberta?.id === cancelada ? aberta.mensagens.length : 0);
        }
        avisos.mostrar({
          texto: "Consulta cancelada nesta tela. Se o tribunal ainda responder, a resposta entra na conversa.",
          duracao: 7000,
        });
        return;
      }
      if (novaId) {
        await api(`/conversations/${novaId}`, { method: "DELETE" }).catch(() => undefined);
        mexerNaLista((current) => current.filter((item) => item.id !== novaId));
      }
      if (envioRef.current !== envio) {
        setPergunta((atual) => (atual.trim() ? atual : texto));
        return;
      }
      setPendente(null);
      setDestaque("");
      setPergunta(texto);
      if (error instanceof ApiError && error.status === 402) {
        api<{ assinatura: Assinatura | null }>("/me")
          .then((me) => setAssinatura(me.assinatura))
          .catch(() => setAssinatura(null));
      }
      falhar(error, onUnauthorized, setErro);
    } finally {
      if (cancelarRef.current === controle) {
        cancelarRef.current = null;
      }
      if (envioRef.current === envio) {
        ocupadoRef.current = false;
        setEnviando(false);
        setEmEnvio(null);
      }
    }
  }

  function cancelarEnvio() {
    cancelarRef.current?.abort();
  }

  /** O servidor pode terminar a consulta cancelada; a resposta entra na conversa quando for gravada. */
  function acompanharCancelada(id: string, contagem: number) {
    let tentativas = 0;
    const seguir = () => {
      tentativas += 1;
      api<ConversaAberta>(`/conversations/${id}`)
        .then((fresca) => {
          if (fresca.mensagens.length > contagem) {
            gravarCache(chaveConversa(id), fresca);
            mexerNaLista((atual) => [resumoDe(fresca), ...atual.filter((item) => item.id !== id)]);
            setAberta((atual) => (atual?.id === id && !ocupadoRef.current ? fresca : atual));
            return;
          }
          if (tentativas < 8) {
            window.setTimeout(seguir, 4000);
          }
        })
        .catch(() => undefined);
    };
    window.setTimeout(seguir, 4000);
  }

  function pedirRecorte(texto: string, pedido?: RecortePedido) {
    if (enviando || anexo.extraindo) {
      return;
    }
    void enviarTexto(texto, true, pedido);
  }

  return {
    enviando,
    pendente,
    destaque,
    emEnvio,
    envioRef,
    enviarTexto,
    cancelarEnvio,
    deixarEnvio,
    pedirRecorte,
  };
}
