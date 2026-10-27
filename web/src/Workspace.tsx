import { ChangeEvent, FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { Andamento } from "./Andamento";
import { Answer } from "./Answer";
import { ApiError, Conversa, ConversaAberta, Mensagem, api } from "./api";
import { baixar, conversaEmMarkdown, conversaEmWord, nomeDoArquivo } from "./citacao";
import { Atalho, ariaAtalho, emCampo, useAtalhos } from "./atalhos";
import { PilhaDeAvisos, useAvisos } from "./Avisos";
import { alterarRenovacao, type Assinatura } from "./billing";
import { apagarCache, gravarCache, lerCache, revalidar } from "./cache";
import { MenuDeComandos, type Comando } from "./Comandos";
import { PainelApagar } from "./Documentos";
import { Retrato, Wordmark } from "./brand";
import { extractFile } from "./extract";
import { type RecortePedido } from "./formatAnswer";
import { useArrastar, useEstreito, useFechar, usePresenca } from "./gestos";
import { Icon } from "./icons";
import { tocar } from "./sounds";
import { useDitado } from "./speech";
import { Esqueleto, EsqueletoFio, EsqueletoLista, EsqueletoPainel } from "./Skeleton";
import { BotaoTema, aplicarTema, seguirSistema, temaAtual, temaGuardado } from "./modo";
import { comTransicao } from "./transicao";
import {
  definirTribunal,
  nomeTribunal,
  ramoTribunal,
  tribunalSalvo,
  TRIBUNAIS,
  ultimoDoRamo,
  type CodigoTribunal,
  type Ramo,
} from "./tribunais";

const EXEMPLOS = [
  { rotulo: "Danos morais em 2024", pergunta: "danos morais em 2024" },
  { rotulo: "Erro médico em janeiro de 2024", pergunta: "erro médico em janeiro de 2024" },
  { rotulo: "Um número de processo", pergunta: "1015366-43.2020.8.26.0008" },
];

/** A lista volta ao servidor quando a aba retorna depois deste tempo. */
const REVALIDAR_LISTA = 30_000;

type Retirada = { item: Conversa; indice: number; arquivada: boolean; aberta: ConversaAberta | null };

export function Workspace({
  email,
  onLeave,
  onUnauthorized,
}: {
  email: string;
  onLeave: () => void;
  onUnauthorized: () => void;
}) {
  const [conversas, setConversas] = useState<Conversa[]>([]);
  const [arquivadas, setArquivadas] = useState(false);
  const [avisoCopia, setAvisoCopia] = useState("");
  const [novaPronta, setNovaPronta] = useState(false);
  const [copiado, setCopiado] = useState("");
  const [aberta, setAberta] = useState<ConversaAberta | null>(null);
  const [pergunta, setPergunta] = useState("");
  const [documento, setDocumento] = useState("");
  const [arquivo, setArquivo] = useState("");
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [extraindo, setExtraindo] = useState(false);
  const [menu, setMenu] = useState(false);
  const [comandos, setComandos] = useState(false);
  const [carregando, setCarregando] = useState(true);
  const [versaoLista, setVersaoLista] = useState(0);
  const [abrindo, setAbrindo] = useState(false);
  const [pendente, setPendente] = useState<Mensagem | null>(null);
  const [destaque, setDestaque] = useState("");
  const [assinatura, setAssinatura] = useState<Assinatura | null | undefined>(
    () => lerCache<Assinatura | null>(`${email}:me`),
  );
  const [painel, setPainel] = useState(false);
  const [apagandoConta, setApagandoConta] = useState(false);
  const [confirmarRenovacao, setConfirmarRenovacao] = useState(false);
  const [renovando, setRenovando] = useState<"" | "manter" | "cancelar">("");
  const [avisoRenovacao, setAvisoRenovacao] = useState("");
  const [erroRenovacao, setErroRenovacao] = useState("");
  const [tribunal, setTribunal] = useState<CodigoTribunal>(tribunalSalvo);
  const arquivoRef = useRef<HTMLInputElement>(null);
  const copiaTimer = useRef(0);
  const novaTimer = useRef(0);
  const perguntaRef = useRef<HTMLTextAreaElement>(null);
  const ladoRef = useRef<HTMLElement>(null);
  const listaArquivo = useRef(false);
  const fimRef = useRef<HTMLDivElement>(null);
  const renovandoRef = useRef(false);
  const envioRef = useRef(0);
  const ocupadoRef = useRef(false);
  const cancelarRef = useRef<AbortController | null>(null);
  const [emEnvio, setEmEnvio] = useState<{ conversa: string; envio: string } | null>(null);
  const apagando = useRef(new Set<string>());
  const exclusoes = useRef(new Set<Promise<void>>());
  const ultimaLista = useRef(0);
  const estreito = useEstreito();
  const avisos = useAvisos();
  const { ouvindo, comecar, parar } = useDitado(setPergunta, setErro);

  const chaveLista = useCallback(
    (arquivada: boolean) => `${email}:lista:${arquivada ? "arquivadas" : "conversas"}`,
    [email],
  );
  const chaveConversa = useCallback((id: string) => `${email}:conversa:${id}`, [email]);

  useFechar(menu && estreito, () => setMenu(false));
  useArrastar(ladoRef, { eixo: "x", sentido: -1, aoDispensar: () => setMenu(false), ativo: estreito && menu });

  useEffect(() => {
    revalidar(`${email}:me`, () => api<{ assinatura: Assinatura | null }>("/me").then((me) => me.assinatura))
      .then(setAssinatura)
      .catch(() => setAssinatura((atual) => (atual === undefined ? null : atual)));
  }, [email]);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    if (params.get("assinatura") === "cancelada") {
      setErro("O pagamento foi cancelado.");
      window.history.replaceState({}, "", "/app");
      return;
    }
    if (params.get("assinatura") !== "ok") {
      return;
    }
    let tentativas = 0;
    const timer = window.setInterval(() => {
      tentativas += 1;
      api<{ assinatura: Assinatura | null }>("/me")
        .then((me) => {
          if (me.assinatura || tentativas >= 5) {
            window.clearInterval(timer);
            setAssinatura(me.assinatura);
            gravarCache(`${email}:me`, me.assinatura);
            window.history.replaceState({}, "", "/app");
          }
        })
        .catch(() => {
          if (tentativas >= 5) {
            window.clearInterval(timer);
          }
        });
    }, 1500);
    return () => window.clearInterval(timer);
  }, [email]);

  useEffect(() => () => {
    window.clearTimeout(copiaTimer.current);
    window.clearTimeout(novaTimer.current);
  }, []);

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
          fail(error, onUnauthorized, setErro);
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
  }, [arquivadas, onUnauthorized, chaveLista, versaoLista]);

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

  // Um apagar ainda no prazo de desfazer vai ao servidor quando a página fecha.
  const { encerrarTodos } = avisos;
  useEffect(() => {
    window.addEventListener("pagehide", encerrarTodos);
    return () => {
      window.removeEventListener("pagehide", encerrarTodos);
      encerrarTodos();
    };
  }, [encerrarTodos]);

  useEffect(() => {
    const reduzido = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    fimRef.current?.scrollIntoView({ block: "end", behavior: reduzido ? "auto" : "smooth" });
  }, [aberta, pendente, enviando]);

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

  function deixarEnvio() {
    envioRef.current += 1;
    ocupadoRef.current = false;
    setEnviando(false);
    setPendente(null);
    setDestaque("");
  }

  function precarregar(id: string) {
    if (lerCache(chaveConversa(id)) !== undefined) {
      return;
    }
    revalidar(chaveConversa(id), () => api<ConversaAberta>(`/conversations/${id}`)).catch(() => undefined);
  }

  async function abrir(id: string) {
    deixarEnvio();
    const envio = envioRef.current;
    setErro("");
    setMenu(false);
    const chave = chaveConversa(id);
    const guardada = lerCache<ConversaAberta>(chave);
    if (guardada) {
      comTransicao(() => {
        setAbrindo(false);
        setAberta(guardada);
      }, "conversa");
    } else {
      setAbrindo(true);
    }
    try {
      const fresca = await revalidar(chave, () => api<ConversaAberta>(`/conversations/${id}`));
      if (envioRef.current !== envio) {
        return;
      }
      if (!guardada) {
        comTransicao(() => {
          setAbrindo(false);
          setAberta(fresca);
        }, "conversa");
      } else if (JSON.stringify(fresca) !== JSON.stringify(guardada)) {
        setAberta(fresca);
      }
    } catch (error) {
      if (envioRef.current === envio && !guardada) {
        fail(error, onUnauthorized, setErro);
      }
    } finally {
      if (envioRef.current === envio) {
        setAbrindo(false);
      }
    }
  }

  function nova() {
    deixarEnvio();
    parar();
    setAberta(null);
    setErro("");
    setMenu(false);
  }

  function abrirNova() {
    const seguia = enviando;
    comTransicao(nova, "conversa");
    setNovaPronta(true);
    if (seguia) {
      avisos.mostrar({ texto: "A mensagem segue na lista." });
    }
    window.clearTimeout(novaTimer.current);
    novaTimer.current = window.setTimeout(() => setNovaPronta(false), 1400);
    window.requestAnimationFrame(() => perguntaRef.current?.focus());
  }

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

  async function onFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    setErro("");
    if (!file) {
      setDocumento("");
      setArquivo("");
      return;
    }
    setExtraindo(true);
    try {
      const extracted = await extractFile(file);
      setDocumento(extracted.text);
      setArquivo(extracted.clipped ? `${file.name} · trecho inicial` : file.name);
    } catch (error) {
      setDocumento("");
      setArquivo("");
      event.target.value = "";
      setErro(error instanceof Error ? error.message : "Não consegui ler o arquivo.");
    } finally {
      setExtraindo(false);
    }
  }

  function pedirRecorte(texto: string, pedido?: RecortePedido) {
    if (enviando || extraindo) {
      return;
    }
    void enviarTexto(texto, true, pedido);
  }

  async function enviar(event: FormEvent) {
    event.preventDefault();
    await enviarTexto(pergunta, false);
  }

  async function enviarTexto(bruto: string, recorte: boolean, pedido?: RecortePedido) {
    const texto = bruto.trim();
    const anexo = recorte ? "" : documento;
    if ((!texto && !anexo) || enviando || extraindo || ocupadoRef.current) {
      return;
    }
    parar();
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
      anexo: Boolean(anexo),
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
      lembrarEnvio(id, texto);
      const andamento = crypto.randomUUID();
      setEmEnvio({ conversa: id, envio: andamento });
      const saved = await api<ConversaAberta>(`/conversations/${id}/messages`, {
        method: "POST",
        signal: controle.signal,
        body: JSON.stringify({
          pergunta: texto,
          documento: anexo,
          tribunal,
          andamento,
          ...(pedido ? { recorte: pedido } : {}),
        }),
      });
      gravarCache(chaveConversa(saved.id), saved);
      mexerNaLista((current) => [resumoDe(saved), ...current.filter((item) => item.id !== saved.id)]);
      if (envioRef.current !== envio) {
        return;
      }
      setAberta(saved);
      setPendente(null);
      setDestaque(chave(saved.mensagens.length - 1));
      if (!recorte) {
        setDocumento("");
        setArquivo("");
        if (arquivoRef.current) {
          arquivoRef.current.value = "";
        }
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
        setAssinatura(null);
      }
      fail(error, onUnauthorized, setErro);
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

  function exportar(formato: "md" | "doc") {
    if (!aberta?.mensagens.length) {
      return;
    }
    const titulo = aberta.titulo || "Conversa";
    if (formato === "md") {
      baixar(nomeDoArquivo(titulo, "md"), conversaEmMarkdown(titulo, aberta.mensagens), "text/markdown;charset=utf-8");
    } else {
      baixar(nomeDoArquivo(titulo, "doc"), conversaEmWord(titulo, aberta.mensagens), "application/msword");
    }
    avisos.mostrar({ texto: formato === "md" ? "Conversa exportada em Markdown." : "Conversa exportada para o Word." });
  }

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
            .catch((error) => fail(error, onUnauthorized, setErro));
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
      const copiou = await copiarTexto(url);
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
      fail(error, onUnauthorized, setErro);
    }
  }

  async function sair() {
    avisos.encerrarTodos();
    await Promise.allSettled([...exclusoes.current]);
    await api("/logout", { method: "POST", keepalive: true }).catch(() => undefined);
    onLeave();
  }

  function escolherRamo(proximo: Ramo) {
    if (ramoTribunal(tribunal) === proximo) {
      return;
    }
    escolherTribunal(ultimoDoRamo(proximo));
  }

  function escolherTribunal(codigo: CodigoTribunal) {
    const item = TRIBUNAIS.find((entrada) => entrada.codigo === codigo);
    if (!item?.pronto) {
      return;
    }
    setTribunal(codigo);
    definirTribunal(codigo);
  }

  function abrirPainel() {
    setAvisoRenovacao("");
    setErroRenovacao("");
    setPainel(true);
  }

  function mostrarLista(arquivada: boolean) {
    setArquivadas(arquivada);
  }

  useAtalhos(
    {
      "mod+k": () => setComandos((atual) => !atual),
      "mod+shift+o": () => {
        setComandos(false);
        abrirNova();
      },
      "/": () => perguntaRef.current?.focus(),
      "mod+z": (event) => (emCampo(event.target) ? false : avisos.desfazerUltimo()),
    },
    !painel && !apagandoConta,
  );

  listaArquivo.current = arquivadas;
  const ocupado = enviando || extraindo;
  const podeEnviar = pergunta.trim().length > 0 || documento.length > 0;
  const mensagens = pendente ? [...(aberta?.mensagens ?? []), pendente] : (aberta?.mensagens ?? []);
  const temaEscolhido = temaGuardado();

  const listaDeComandos: Comando[] = [
    { id: "nova", grupo: "Conversa", rotulo: "Nova conversa", icone: "mais", atalho: "mod+shift+o", fazer: abrirNova },
    {
      id: "pergunta",
      grupo: "Conversa",
      rotulo: "Escrever a pergunta",
      icone: "mensagem",
      atalho: "/",
      fazer: () => perguntaRef.current?.focus(),
    },
    {
      id: "anexar",
      grupo: "Conversa",
      rotulo: "Anexar petição",
      icone: "clipe",
      palavras: "arquivo pdf txt",
      fazer: () => arquivoRef.current?.click(),
    },
    {
      id: "ditar",
      grupo: "Conversa",
      rotulo: ouvindo ? "Parar o ditado" : "Ditar a pergunta",
      icone: "microfone",
      palavras: "voz microfone",
      fazer: () => (ouvindo ? parar() : comecar(pergunta)),
    },
    ...(aberta
      ? [
          {
            id: "compartilhar",
            grupo: "Esta conversa",
            rotulo: "Copiar link de compartilhamento",
            icone: "compartilhar" as const,
            fazer: () => void compartilhar(aberta.id),
          },
          {
            id: "exportar-md",
            grupo: "Esta conversa",
            rotulo: "Exportar em Markdown",
            icone: "baixar" as const,
            palavras: "baixar download md texto",
            fazer: () => exportar("md"),
          },
          {
            id: "exportar-doc",
            grupo: "Esta conversa",
            rotulo: "Exportar para o Word",
            icone: "documento" as const,
            palavras: "baixar download doc docx word",
            fazer: () => exportar("doc"),
          },
          {
            id: "arquivar",
            grupo: "Esta conversa",
            rotulo: arquivadas ? "Restaurar esta conversa" : "Arquivar esta conversa",
            icone: arquivadas ? ("restaurar" as const) : ("arquivo" as const),
            fazer: () => void mudarArquivo(aberta.id),
          },
          {
            id: "apagar",
            grupo: "Esta conversa",
            rotulo: "Apagar esta conversa",
            icone: "lixeira" as const,
            palavras: "excluir remover",
            fazer: () => apagar(aberta.id),
          },
        ]
      : []),
    {
      id: "tribunal",
      grupo: "Pesquisa",
      rotulo: `Tribunal · ${nomeTribunal(tribunal)}`,
      icone: "busca",
      palavras: "corte tj trt",
      sub: TRIBUNAIS.filter((item) => item.pronto).map((item) => ({
        id: `tribunal-${item.codigo}`,
        grupo: ramoTribunal(item.codigo) === "trt" ? "Tribunais do trabalho" : "Tribunais de justiça",
        rotulo: item.nome,
        palavras: item.codigo,
        marcado: item.codigo === tribunal,
        fazer: () => escolherTribunal(item.codigo),
      })),
    },
    {
      id: "abrir",
      grupo: "Pesquisa",
      rotulo: "Abrir conversa",
      icone: "mensagem",
      palavras: "historico",
      sub: conversas.map((conversa) => ({
        id: `conversa-${conversa.id}`,
        grupo: arquivadas ? "Arquivadas" : "Conversas",
        rotulo: conversa.titulo,
        palavras: conversa.previa,
        marcado: aberta?.id === conversa.id,
        fazer: () => void abrir(conversa.id),
      })),
    },
    {
      id: "lista",
      grupo: "Pesquisa",
      rotulo: arquivadas ? "Ver as conversas" : "Ver as arquivadas",
      icone: arquivadas ? "mensagem" : "arquivo",
      fazer: () => mostrarLista(!arquivadas),
    },
    {
      id: "aparencia",
      grupo: "Preferências",
      rotulo: "Aparência",
      icone: temaAtual() === "escuro" ? "lua" : "sol",
      palavras: "tema modo claro escuro",
      sub: [
        { id: "tema-claro", grupo: "Aparência", rotulo: "Claro", marcado: temaEscolhido === "claro", fazer: () => aplicarTema("claro", true) },
        { id: "tema-escuro", grupo: "Aparência", rotulo: "Escuro", marcado: temaEscolhido === "escuro", fazer: () => aplicarTema("escuro", true) },
        { id: "tema-sistema", grupo: "Aparência", rotulo: "Igual ao sistema", marcado: temaEscolhido === null, fazer: seguirSistema },
      ],
    },
    { id: "plano", grupo: "Conta", rotulo: "Gerenciar plano", icone: "pessoa", fazer: abrirPainel },
    {
      id: "conectar",
      grupo: "Conta",
      rotulo: "Conectar uma IA",
      icone: "externo",
      palavras: "mcp claude cursor",
      fazer: () => window.location.assign("/mcp"),
    },
    { id: "sair", grupo: "Conta", rotulo: "Sair", icone: "sair", fazer: () => void sair() },
  ];

  return (
    <div className="aplicacao">
      <button
        type="button"
        className="cortina"
        data-estado={menu ? "aberto" : "fechado"}
        aria-label="Fechar conversas"
        aria-hidden={!menu}
        tabIndex={menu ? 0 : -1}
        onClick={() => setMenu(false)}
      />
      <aside ref={ladoRef} className={menu ? "aberta" : ""} inert={estreito && !menu ? true : undefined}>
        <div className="lado-topo">
          <Wordmark />
          <button
            type="button"
            className={novaPronta ? "confirmada" : undefined}
            aria-label={novaPronta ? "Nova conversa aberta" : "Nova conversa"}
            aria-keyshortcuts={ariaAtalho("mod+shift+o")}
            onClick={abrirNova}
          >
            <Icon nome={novaPronta ? "check" : "mais"} />
            {novaPronta ? "Nova conversa aberta" : "Nova conversa"}
            {novaPronta ? null : <Atalho combo="mod+shift+o" className="no-botao" />}
          </button>
          <div className="pilulas" role="tablist" aria-label="Lista de conversas" data-selecao={arquivadas ? "arquivadas" : "conversas"}>
            <button type="button" role="tab" aria-selected={!arquivadas} onClick={() => mostrarLista(false)}>
              Conversas
            </button>
            <button type="button" role="tab" aria-selected={arquivadas} onClick={() => mostrarLista(true)}>
              Arquivadas
            </button>
          </div>
        </div>
        <ul className="lista" key={arquivadas ? "arquivadas" : "conversas"}>
          {carregando ? (
            <EsqueletoLista />
          ) : conversas.length === 0 ? (
            <li className="lista-espera">{arquivadas ? "Nenhuma conversa arquivada." : "Nenhuma conversa ainda."}</li>
          ) : (
            conversas.map((conversa) => (
              <li key={conversa.id} className={aberta?.id === conversa.id ? "item ativo" : "item"}>
                <button
                  type="button"
                  className="item-abrir"
                  onClick={() => void abrir(conversa.id)}
                  onPointerEnter={(event) => event.pointerType === "mouse" && precarregar(conversa.id)}
                  onPointerDown={() => precarregar(conversa.id)}
                  onFocus={() => precarregar(conversa.id)}
                >
                  <Icon nome="mensagem" />
                  <span className="item-texto">
                    <strong>{conversa.titulo}</strong>
                    <span className={copiado === conversa.id ? "item-aviso" : undefined}>
                      {copiado === conversa.id ? "Link copiado." : (conversa.previa || "Sem mensagens")}
                    </span>
                  </span>
                </button>
                <div className="item-acoes">
                  <button
                    type="button"
                    aria-label={arquivadas ? `Restaurar ${conversa.titulo}` : `Arquivar ${conversa.titulo}`}
                    title={arquivadas ? "Restaurar" : "Arquivar"}
                    onClick={() => void mudarArquivo(conversa.id)}
                  >
                    <Icon nome={arquivadas ? "restaurar" : "arquivo"} />
                  </button>
                  <button
                    type="button"
                    className={copiado === conversa.id ? "copiado" : undefined}
                    aria-label={copiado === conversa.id ? `Link copiado de ${conversa.titulo}` : `Compartilhar ${conversa.titulo}`}
                    title="Compartilhar"
                    onClick={(event) => {
                      event.stopPropagation();
                      void compartilhar(conversa.id);
                    }}
                  >
                    <Icon nome={copiado === conversa.id ? "check" : "compartilhar"} />
                  </button>
                  <button
                    type="button"
                    className="apagar"
                    aria-label={`Apagar ${conversa.titulo}`}
                    title="Apagar"
                    onClick={() => apagar(conversa.id)}
                  >
                    <Icon nome="lixeira" />
                  </button>
                </div>
              </li>
            ))
          )}
        </ul>
        <footer className="conta">
          <button type="button" className="quem" aria-label="Gerenciar plano" onClick={abrirPainel}>
            <Icon nome="pessoa" />
            <span>
              <strong>{email}</strong>
              <small>
                {assinatura === undefined ? (
                  <Esqueleto className="esqueleto-linha curta" />
                ) : assinatura ? (
                  `Plano ${assinatura.nome}`
                ) : (
                  "Sem plano"
                )}
              </small>
            </span>
          </button>
          <button type="button" className="texto" onClick={() => void sair()}>
            <Icon nome="sair" />
            Sair
          </button>
        </footer>
      </aside>
      <PainelPlano
        aberto={painel}
        assinatura={assinatura}
        confirmar={confirmarRenovacao}
        renovando={renovando}
        aviso={avisoRenovacao}
        falha={erroRenovacao}
        onFechar={() => {
          setPainel(false);
          setConfirmarRenovacao(false);
          setAvisoRenovacao("");
          setErroRenovacao("");
        }}
        onApagar={() => {
          setPainel(false);
          setApagandoConta(true);
        }}
        onRenovar={async (manter) => {
          if (renovandoRef.current) {
            return;
          }
          setErroRenovacao("");
          if (!manter && !confirmarRenovacao) {
            setConfirmarRenovacao(true);
            setAvisoRenovacao("Toque de novo para cancelar a renovação.");
            return;
          }
          renovandoRef.current = true;
          setAvisoRenovacao("");
          setRenovando(manter ? "manter" : "cancelar");
          try {
            const seguinte = await alterarRenovacao(manter);
            setAssinatura(seguinte);
            gravarCache(`${email}:me`, seguinte);
            setConfirmarRenovacao(false);
            setAvisoRenovacao(manter ? "A renovação foi mantida." : "A renovação foi cancelada.");
          } catch (error) {
            if (error instanceof ApiError && error.status === 401) {
              onUnauthorized();
              return;
            }
            setErroRenovacao(error instanceof Error ? error.message : "Não foi possível alterar a renovação.");
          } finally {
            renovandoRef.current = false;
            setRenovando("");
          }
        }}
      />
      {apagandoConta ? (
        <PainelApagar
          onFechar={() => setApagandoConta(false)}
          onApagada={() => {
            setApagandoConta(false);
            onLeave();
          }}
        />
      ) : null}
      <MenuDeComandos aberto={comandos} comandos={listaDeComandos} onFechar={() => setComandos(false)} />
      <PilhaDeAvisos avisos={avisos.avisos} onRemover={avisos.remover} />
      <section className="conversa">
        <header className="barra">
          <button
            type="button"
            className="texto menu"
            aria-label="Conversas"
            aria-expanded={menu}
            onClick={() => setMenu((value) => !value)}
          >
            <Icon nome="menu" />
            <span>Conversas</span>
          </button>
          <h1>
            {abrindo ? (
              <>
                <span className="sr">Carregando a conversa</span>
                <Esqueleto className="esqueleto-titulo" />
              </>
            ) : (
              aberta?.titulo || "JurisBusca"
            )}
          </h1>
          <div className="barra-acoes">
            <button
              type="button"
              className="abrir-comandos"
              aria-label="Comandos"
              aria-keyshortcuts={ariaAtalho("mod+k")}
              aria-haspopup="dialog"
              onClick={() => setComandos(true)}
            >
              <Icon nome="busca" />
              <span>Comandos</span>
              <Atalho combo="mod+k" />
            </button>
            <BotaoTema />
            <div className="seletor-corte">
              <div
                className="pilulas"
                role="tablist"
                aria-label="Ramo da justiça"
                data-selecao={ramoTribunal(tribunal)}
              >
                <button
                  type="button"
                  role="tab"
                  aria-selected={ramoTribunal(tribunal) === "tj"}
                  disabled={enviando}
                  onClick={() => escolherRamo("tj")}
                >
                  TJ
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={ramoTribunal(tribunal) === "trt"}
                  disabled={enviando}
                  onClick={() => escolherRamo("trt")}
                >
                  TRT
                </button>
              </div>
              <label className="tribunal">
                <span className="sr">Tribunal</span>
                <select
                  aria-label="Tribunal"
                  title={nomeTribunal(tribunal)}
                  value={tribunal}
                  disabled={enviando}
                  onChange={(event) => escolherTribunal(event.target.value as CodigoTribunal)}
                >
                  <optgroup label="Disponíveis">
                    {TRIBUNAIS.filter((item) => item.pronto && ramoTribunal(item.codigo) === ramoTribunal(tribunal)).map(
                      (item) => (
                        <option key={item.codigo} value={item.codigo}>
                          {item.nome}
                        </option>
                      ),
                    )}
                  </optgroup>
                  {TRIBUNAIS.some((item) => !item.pronto && ramoTribunal(item.codigo) === ramoTribunal(tribunal)) ? (
                    <optgroup label="Em breve">
                      {TRIBUNAIS.filter((item) => !item.pronto && ramoTribunal(item.codigo) === ramoTribunal(tribunal)).map(
                        (item) => (
                          <option key={item.codigo} value={item.codigo} disabled>
                            {item.nome} · em breve
                          </option>
                        ),
                      )}
                    </optgroup>
                  ) : null}
                </select>
              </label>
            </div>
          </div>
        </header>
        <div className="fio">
          {avisoCopia ? (
            <p className="copia-aviso" role="status">
              {avisoCopia}
            </p>
          ) : null}
          {abrindo ? (
            <EsqueletoFio rotulo="Carregando a conversa" />
          ) : mensagens.length ? (
            mensagens.map((mensagem, index) => {
              const id = mensagem.quando === "agora" ? "pendente" : chave(index);
              const chega = id === destaque ? " chega" : "";
              return mensagem.papel === "user" ? (
                <p className={`eu${chega}`} key={id}>
                  <span className="sr">Você</span>
                  {mensagem.tribunal ? <small>{nomeTribunal(mensagem.tribunal)}</small> : null}
                  {mensagem.texto}
                  {mensagem.anexo ? <small>Arquivo anexado</small> : null}
                </p>
              ) : (
                <div className={`fala${chega}`} key={id}>
                  <Retrato />
                  <div className="resposta">
                    <span className="sr">JurisBusca</span>
                    <Answer text={mensagem.texto} onRecorte={pedirRecorte} />
                  </div>
                </div>
              );
            })
          ) : (
            <div className="vazio">
              <Retrato grande nome />
              <h2>O que o tribunal já decidiu?</h2>
              <p>
                Um tema e um período, como danos morais em 2024, já consultam o tribunal.
                Sem período, o filtro é confirmado antes da busca.
              </p>
              <div className="exemplos">
                {EXEMPLOS.map((exemplo) => (
                  <button
                    key={exemplo.pergunta}
                    type="button"
                    onClick={() => void enviarTexto(exemplo.pergunta, false)}
                  >
                    {exemplo.rotulo}
                  </button>
                ))}
              </div>
              <p className="dica-comandos" aria-hidden="true">
                <Atalho combo="mod+k" /> abre os comandos. <Atalho combo="/" /> vai para a pergunta.
              </p>
            </div>
          )}
          {enviando && emEnvio ? (
            <Andamento
              key={emEnvio.envio}
              conversa={emEnvio.conversa}
              envio={emEnvio.envio}
              tribunal={tribunal}
              onCancelar={cancelarEnvio}
            />
          ) : enviando ? (
            <div className="fala">
              <Retrato />
              <p className="espera" role="status">
                <span className="pontos" aria-hidden="true"><i /><i /><i /></span>
                {consultaEmAndamento(tribunal)}
              </p>
            </div>
          ) : null}
          <div ref={fimRef} />
        </div>
        <form className="compositor" onSubmit={enviar}>
          {assinatura === undefined ? (
            <div className="aviso-plano" role="status">
              <span className="sr">Carregando o plano</span>
              <Esqueleto className="esqueleto-linha" />
              <Esqueleto className="esqueleto-botao" />
            </div>
          ) : assinatura === null ? (
            <div className="aviso-plano">
              <p>Assine um plano para enviar mensagens.</p>
            </div>
          ) : null}
          {erro ? (
            <p className="erro" id="erro-envio" role="alert">
              {erro}
              {podeRepetir(erro) ? (
                <button type="button" onClick={() => void enviarTexto(pergunta, false)}>
                  Tentar de novo
                </button>
              ) : null}
            </p>
          ) : null}
          <label className="sr" htmlFor="pergunta">Pergunta</label>
          <textarea
            id="pergunta"
            ref={perguntaRef}
            value={pergunta}
            onChange={(event) => setPergunta(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                event.currentTarget.form?.requestSubmit();
              }
            }}
            disabled={enviando}
            placeholder="Tema e período, como danos morais em 2024"
            aria-invalid={erro ? true : undefined}
            aria-errormessage={erro ? "erro-envio" : undefined}
            aria-keyshortcuts="/"
            rows={2}
            maxLength={2000}
          />
          {ouvindo ? <p className="ouvindo" role="status">Ouvindo… fale a pergunta</p> : null}
          <div className="acoes">
            <div className="ferramentas">
              <button
                type="button"
                className={ouvindo ? "microfone ativo" : "microfone"}
                aria-pressed={ouvindo}
                disabled={enviando}
                onClick={() => {
                  if (ouvindo) {
                    parar();
                    return;
                  }
                  setErro("");
                  comecar(pergunta);
                }}
              >
                <Icon nome="microfone" />
                {ouvindo ? "Ouvindo" : "Ditar"}
              </button>
              <label className="anexo" htmlFor="arquivo">
                <Icon nome="clipe" />
                {extraindo ? (
                  <>
                    <span className="sr">Lendo o arquivo</span>
                    <Esqueleto className="esqueleto-linha curta" />
                  </>
                ) : (
                  arquivo || "Anexar"
                )}
              </label>
              <input
                ref={arquivoRef}
                id="arquivo"
                type="file"
                accept=".pdf,.txt,application/pdf,text/plain"
                onChange={onFile}
              />
            </div>
            <button type="submit" disabled={ocupado || !podeEnviar} aria-busy={enviando} aria-keyshortcuts="Enter">
              {enviando ? "Enviando" : (
                <>
                  <Icon nome="enviar" />
                  Enviar
                  <Atalho combo="enter" className="no-botao" />
                </>
              )}
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}

function resumoDe(conversa: ConversaAberta): Conversa {
  return {
    id: conversa.id,
    titulo: conversa.titulo,
    previa: conversa.previa,
    atualizado: conversa.atualizado,
    arquivada: conversa.arquivada,
  };
}

async function copiarTexto(texto: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(texto);
    return true;
  } catch {
    // A cópia pelo clipboard perde o clique depois do pedido. O campo selecionado ainda copia.
  }
  const campo = document.createElement("textarea");
  campo.value = texto;
  campo.setAttribute("readonly", "");
  campo.style.position = "fixed";
  campo.style.top = "0";
  campo.style.left = "0";
  campo.style.opacity = "0";
  document.body.appendChild(campo);
  campo.focus();
  campo.select();
  let copiou = false;
  try {
    copiou = document.execCommand("copy");
  } catch {
    copiou = false;
  }
  campo.remove();
  return copiou;
}

function consultaEmAndamento(tribunal: string): string {
  return `Consultando o ${tribunal || "TJSP"}. A primeira página volta nesta conversa.`;
}

function mensagemDeFalha(error: unknown): string {
  if (error instanceof TypeError) {
    return "Não foi possível falar com o servidor. A mensagem foi mantida.";
  }
  if (error instanceof ApiError && error.status === 504) {
    return "A página esperou demais. Abra a conversa de novo antes de enviar outra vez. A mensagem foi mantida.";
  }
  if (error instanceof ApiError && error.status >= 500) {
    const base = error.message.trim() || "A consulta não foi concluída. Tente de novo em instantes.";
    if (/mensagem foi mantida/i.test(base)) {
      return base;
    }
    return `${base} A mensagem foi mantida.`;
  }
  if (error instanceof Error && error.message) {
    return error.message;
  }
  return "Não foi possível concluir.";
}

function podeRepetir(texto: string): boolean {
  return /mensagem foi mantida/i.test(texto);
}

type PropsDoPlano = {
  assinatura: Assinatura | null | undefined;
  confirmar: boolean;
  renovando: "" | "manter" | "cancelar";
  aviso: string;
  falha: string;
  onFechar: () => void;
  onApagar: () => void;
  onRenovar: (manter: boolean) => void;
};

function PainelPlano({ aberto, ...props }: PropsDoPlano & { aberto: boolean }) {
  const { montado, estado } = usePresenca(aberto, 260);
  useFechar(aberto && props.renovando === "", props.onFechar);
  if (!montado) {
    return null;
  }
  return <CartaoDoPlano {...props} estado={estado} />;
}

function CartaoDoPlano({
  assinatura,
  confirmar,
  renovando,
  aviso,
  falha,
  onFechar,
  onApagar,
  onRenovar,
  estado,
}: PropsDoPlano & { estado: "aberto" | "fechado" }) {
  const cartaoRef = useRef<HTMLDivElement>(null);
  const estreito = useEstreito();
  useArrastar(cartaoRef, { eixo: "y", sentido: 1, aoDispensar: onFechar, alca: ".painel-alca", ativo: estreito && renovando === "" });
  const ate = assinatura ? dataPorExtenso(assinatura.ate) : "";
  const andamento = renovando === "manter" ? "Mantendo a renovação…" : renovando === "cancelar" ? "Cancelando a renovação…" : "";
  return (
    <div className="painel" data-estado={estado} role="presentation" onClick={renovando ? undefined : onFechar}>
      <div
        ref={cartaoRef}
        className="painel-cartao"
        role="dialog"
        aria-modal="true"
        aria-labelledby="plano-titulo"
        aria-busy={renovando !== ""}
        data-estado={estado}
        onClick={(event) => event.stopPropagation()}
      >
        <div className="painel-alca" aria-hidden="true" />
        <p className="olho">Seu plano</p>
        <h2 id="plano-titulo">
          {assinatura === undefined ? (
            <>
              <span className="sr">Carregando o plano</span>
              <Esqueleto className="esqueleto-titulo" />
            </>
          ) : assinatura ? (
            assinatura.nome
          ) : (
            "Sem plano"
          )}
        </h2>
        {assinatura === undefined ? (
          <EsqueletoPainel />
        ) : assinatura ? (
          <>
            {assinatura.gerenciavel === false ? (
              <p>{assinatura.ilimitado ? "Mensagens ilimitadas." : `${assinatura.usadas} de ${assinatura.mensagens} mensagens neste período.`} O plano segue até {ate}.</p>
            ) : (
              <>
                <p>{assinatura.preco} por mês. {assinatura.ilimitado ? "Mensagens ilimitadas." : `${assinatura.usadas} de ${assinatura.mensagens} mensagens neste período.`}</p>
                <p>{assinatura.renova ? `A renovação é em ${ate}.` : `A renovação está cancelada. O plano segue até ${ate}.`}</p>
              </>
            )}
            {andamento ? (
              <p className="painel-status" role="status">
                <span className="sr">{andamento}</span>
                <Esqueleto className="esqueleto-linha media" />
              </p>
            ) : null}
            {falha ? <p className="erro" role="alert">{falha}</p> : null}
            {!andamento && !falha && aviso ? <p className="painel-status" role="status">{aviso}</p> : null}
            <div className="painel-acoes">
              {assinatura.gerenciavel === false ? null : assinatura.renova ? (
                <button type="button" className={confirmar ? "perigo confirma" : "perigo"} disabled={renovando !== ""} aria-busy={renovando === "cancelar"} onClick={() => onRenovar(false)}>
                  {renovando === "cancelar" ? <Esqueleto className="esqueleto-no-botao" /> : confirmar ? "Confirmar cancelamento" : "Cancelar renovação"}
                </button>
              ) : (
                <button type="button" className="acao" disabled={renovando !== ""} aria-busy={renovando === "manter"} onClick={() => onRenovar(true)}>
                  {renovando === "manter" ? <Esqueleto className="esqueleto-no-botao" /> : "Manter renovação"}
                </button>
              )}
              <button type="button" className="secundario" disabled={renovando !== ""} onClick={onFechar}>Fechar</button>
            </div>
          </>
        ) : (
          <>
            <p>Assine um plano para enviar mensagens.</p>
            <div className="painel-acoes">
              <button type="button" className="secundario" onClick={onFechar}>Fechar</button>
            </div>
          </>
        )}
        {assinatura !== undefined ? (
          <div className="conexao">
            <p>
              Para pesquisar no Claude, no ChatGPT, no Cursor ou no VS Code. A IA abre o login desta conta e você autoriza, sem token para copiar.
            </p>
            <a className="secundario" href="/mcp" data-prerender="">
              Conectar uma IA
            </a>
          </div>
        ) : null}
        {assinatura !== undefined ? (
          <button type="button" className="apagar-conta" disabled={renovando !== ""} onClick={onApagar}>
            Apagar conta
          </button>
        ) : null}
      </div>
    </div>
  );
}

function dataPorExtenso(iso: string) {
  const data = new Date(iso);
  if (Number.isNaN(data.getTime())) {
    return iso;
  }
  return new Intl.DateTimeFormat("pt-BR", { dateStyle: "long" }).format(data);
}

function chave(index: number) {
  return `msg-${index}`;
}

function fail(error: unknown, onUnauthorized: () => void, setErro: (value: string) => void) {
  if (error instanceof ApiError && error.status === 401) {
    onUnauthorized();
    return;
  }
  setErro(mensagemDeFalha(error));
}
