import { ChangeEvent, FormEvent, useEffect, useRef, useState } from "react";
import { Answer } from "./Answer";
import { ApiError, Conversa, ConversaAberta, Mensagem, api } from "./api";
import { abrirCheckout, alterarRenovacao, type Assinatura } from "./billing";
import { PainelApagar } from "./Documentos";
import { Retrato, Wordmark } from "./brand";
import { extractFile } from "./extract";
import { type RecortePedido } from "./formatAnswer";
import { Icon } from "./icons";
import { tocar } from "./sounds";
import { useDitado } from "./speech";
import { Esqueleto, EsqueletoFio, EsqueletoLista, EsqueletoPainel } from "./Skeleton";
import { BotaoTema } from "./modo";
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

const SEGURAR_EXCLUSAO = 900;

const EXEMPLOS = [
  { rotulo: "Danos morais em 2024", pergunta: "danos morais em 2024" },
  { rotulo: "Erro médico em janeiro de 2024", pergunta: "erro médico em janeiro de 2024" },
  { rotulo: "Um número de processo", pergunta: "1015366-43.2020.8.26.0008" },
];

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
  const [arquivoEstado, setArquivoEstado] = useState<Record<string, "andamento" | "feito">>({});
  const [avisoLista, setAvisoLista] = useState("");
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
  const [carregando, setCarregando] = useState(true);
  const [abrindo, setAbrindo] = useState(false);
  const [assinando, setAssinando] = useState(false);
  const [segurando, setSegurando] = useState("");
  const [progresso, setProgresso] = useState(0);
  const [pendente, setPendente] = useState<Mensagem | null>(null);
  const [destaque, setDestaque] = useState("");
  const [assinatura, setAssinatura] = useState<Assinatura | null | undefined>(undefined);
  const [painel, setPainel] = useState(false);
  const [apagandoConta, setApagandoConta] = useState(false);
  const [confirmarRenovacao, setConfirmarRenovacao] = useState(false);
  const [renovando, setRenovando] = useState<"" | "manter" | "cancelar">("");
  const [avisoRenovacao, setAvisoRenovacao] = useState("");
  const [erroRenovacao, setErroRenovacao] = useState("");
  const [tribunal, setTribunal] = useState<CodigoTribunal>(tribunalSalvo);
  const arquivoRef = useRef<HTMLInputElement>(null);
  const avisoListaTimer = useRef(0);
  const copiaTimer = useRef(0);
  const novaTimer = useRef(0);
  const perguntaRef = useRef<HTMLTextAreaElement>(null);
  const listaArquivo = useRef(false);
  const fimRef = useRef<HTMLDivElement>(null);
  const renovandoRef = useRef(false);
  const envioRef = useRef(0);
  const ocupadoRef = useRef(false);
  const exclusaoRef = useRef<number | null>(null);
  const exclusaoConcluida = useRef(false);
  const { ouvindo, comecar, parar } = useDitado(setPergunta, setErro);

  useEffect(() => {
    api<{ assinatura: Assinatura | null }>("/me")
      .then((me) => setAssinatura(me.assinatura))
      .catch(() => setAssinatura(null));
  }, []);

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
  }, []);

  useEffect(() => () => {
    if (exclusaoRef.current !== null) {
      window.cancelAnimationFrame(exclusaoRef.current);
    }
    window.clearTimeout(avisoListaTimer.current);
    window.clearTimeout(copiaTimer.current);
    window.clearTimeout(novaTimer.current);
  }, []);

  useEffect(() => {
    let ativo = true;
    setCarregando(true);
    const caminho = arquivadas ? "/conversations/arquivadas" : "/conversations";
    api<{ conversas: Conversa[] }>(caminho)
      .then((payload) => {
        if (ativo) {
          setConversas(payload.conversas);
        }
      })
      .catch((error) => {
        if (ativo) {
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
  }, [arquivadas, onUnauthorized]);

  useEffect(() => {
    const reduzido = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    fimRef.current?.scrollIntoView({ block: "end", behavior: reduzido ? "auto" : "smooth" });
  }, [aberta, pendente, enviando]);

  function deixarEnvio() {
    envioRef.current += 1;
    ocupadoRef.current = false;
    setEnviando(false);
    setPendente(null);
    setDestaque("");
  }

  async function abrir(id: string) {
    deixarEnvio();
    setErro("");
    soltarExclusao();
    setMenu(false);
    setAbrindo(true);
    try {
      setAberta(await api<ConversaAberta>(`/conversations/${id}`));
    } catch (error) {
      fail(error, onUnauthorized, setErro);
    } finally {
      setAbrindo(false);
    }
  }

  function nova() {
    deixarEnvio();
    parar();
    setAberta(null);
    setErro("");
    soltarExclusao();
    setMenu(false);
  }

  function abrirNova() {
    const seguia = enviando;
    nova();
    setNovaPronta(true);
    mostrarAvisoLista(seguia ? "A mensagem segue na lista." : "Nova conversa.");
    window.clearTimeout(novaTimer.current);
    novaTimer.current = window.setTimeout(() => setNovaPronta(false), 1400);
    window.requestAnimationFrame(() => perguntaRef.current?.focus());
  }

  function lembrarEnvio(id: string, texto: string) {
    const previa = texto || "Arquivo anexado";
    setConversas((current) => {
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
      setErro("Assine o plano Teste para enviar mensagens. Ele custa R$ 1 por mês e inclui 15 mensagens.");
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
    try {
      let id = aberta?.id;
      if (!id) {
        const created = await api<Conversa>("/conversations", { method: "POST" });
        id = created.id;
        novaId = created.id;
      }
      lembrarEnvio(id, texto);
      const saved = await api<ConversaAberta>(`/conversations/${id}/messages`, {
        method: "POST",
        body: JSON.stringify({
          pergunta: texto,
          documento: anexo,
          tribunal,
          ...(pedido ? { recorte: pedido } : {}),
        }),
      });
      setConversas((current) => [saved, ...current.filter((item) => item.id !== saved.id)]);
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
      if (novaId) {
        await api(`/conversations/${novaId}`, { method: "DELETE" }).catch(() => undefined);
        setConversas((current) => current.filter((item) => item.id !== novaId));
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
      if (envioRef.current === envio) {
        ocupadoRef.current = false;
        setEnviando(false);
      }
    }
  }

  function soltarExclusao() {
    if (exclusaoConcluida.current) {
      return;
    }
    if (exclusaoRef.current !== null) {
      window.cancelAnimationFrame(exclusaoRef.current);
      exclusaoRef.current = null;
    }
    setSegurando("");
    setProgresso(0);
  }

  function segurarExclusao(id: string) {
    if (exclusaoRef.current !== null || exclusaoConcluida.current) {
      return;
    }
    const inicio = performance.now();
    setSegurando(id);
    setProgresso(0);
    const quadro = (agora: number) => {
      const fracao = Math.min(1, (agora - inicio) / SEGURAR_EXCLUSAO);
      setProgresso(fracao);
      if (fracao < 1) {
        exclusaoRef.current = window.requestAnimationFrame(quadro);
        return;
      }
      exclusaoRef.current = null;
      exclusaoConcluida.current = true;
      void apagar(id);
    };
    exclusaoRef.current = window.requestAnimationFrame(quadro);
  }

  async function apagar(id: string) {
    try {
      await api(`/conversations/${id}`, { method: "DELETE" });
      setConversas((current) => current.filter((item) => item.id !== id));
      if (aberta?.id === id) {
        nova();
      }
    } catch (error) {
      fail(error, onUnauthorized, setErro);
    } finally {
      exclusaoConcluida.current = false;
      setSegurando("");
      setProgresso(0);
    }
  }

  function mostrarAvisoLista(texto: string, duracao = 4000) {
    setAvisoLista(texto);
    window.clearTimeout(avisoListaTimer.current);
    avisoListaTimer.current = window.setTimeout(() => setAvisoLista(""), duracao);
  }

  async function mudarArquivo(id: string) {
    if (arquivoEstado[id]) {
      return;
    }
    const arquivar = !arquivadas;
    const listaNaHora = arquivadas;
    setArquivoEstado((atual) => ({ ...atual, [id]: "andamento" }));
    try {
      await api(`/conversations/${id}/arquivo`, {
        method: "POST",
        body: JSON.stringify({ arquivada: arquivar }),
      });
      setArquivoEstado((atual) => ({ ...atual, [id]: "feito" }));
      mostrarAvisoLista(arquivar ? "Conversa arquivada." : "Conversa restaurada.");
      if (arquivar && aberta?.id === id) {
        nova();
      }
      window.setTimeout(() => {
        if (listaArquivo.current === listaNaHora) {
          setConversas((current) => current.filter((item) => item.id !== id));
        }
        setArquivoEstado((atual) => {
          const seguinte = { ...atual };
          delete seguinte[id];
          return seguinte;
        });
      }, 1100);
    } catch (error) {
      setArquivoEstado((atual) => {
        const seguinte = { ...atual };
        delete seguinte[id];
        return seguinte;
      });
      fail(error, onUnauthorized, setErro);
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
        copiaTimer.current = window.setTimeout(() => setCopiado(""), 5000);
        return;
      }
      setAvisoCopia(`Não foi possível copiar. Selecione o link: ${url}`);
      mostrarAvisoLista(`Não foi possível copiar. O link é ${url}`, 12000);
      copiaTimer.current = window.setTimeout(() => setAvisoCopia(""), 12000);
    } catch (error) {
      fail(error, onUnauthorized, setErro);
    }
  }

  async function sair() {
    await api("/logout", { method: "POST" }).catch(() => undefined);
    onLeave();
  }

  function escolherRamo(proximo: Ramo) {
    if (ramoTribunal(tribunal) === proximo) {
      return;
    }
    const codigo = ultimoDoRamo(proximo);
    setTribunal(codigo);
    definirTribunal(codigo);
  }

  listaArquivo.current = arquivadas;
  const ocupado = enviando || extraindo;
  const podeEnviar = pergunta.trim().length > 0 || documento.length > 0;
  const mensagens = pendente ? [...(aberta?.mensagens ?? []), pendente] : (aberta?.mensagens ?? []);

  return (
    <div className="aplicacao">
      {menu ? (
        <button type="button" className="cortina" aria-label="Fechar conversas" onClick={() => setMenu(false)} />
      ) : null}
      <aside className={menu ? "aberta" : ""}>
        <div className="lado-topo">
          <Wordmark />
          <button
            type="button"
            className={novaPronta ? "confirmada" : undefined}
            aria-label={novaPronta ? "Nova conversa aberta" : "Nova conversa"}
            onClick={abrirNova}
          >
            <Icon nome={novaPronta ? "check" : "mais"} />
            {novaPronta ? "Nova conversa aberta" : "Nova conversa"}
          </button>
          <div className="pilulas" role="tablist" aria-label="Lista de conversas" data-selecao={arquivadas ? "arquivadas" : "conversas"}>
            <button type="button" role="tab" aria-selected={!arquivadas} onClick={() => setArquivadas(false)}>
              Conversas
            </button>
            <button type="button" role="tab" aria-selected={arquivadas} onClick={() => setArquivadas(true)}>
              Arquivadas
            </button>
          </div>
          {avisoLista ? (
            <p className={avisoLista.startsWith("Não foi possível") ? "lista-status link" : "lista-status"} role="status">
              {avisoLista}
            </p>
          ) : null}
        </div>
        <ul className="lista">
          {carregando ? (
            <EsqueletoLista />
          ) : conversas.length === 0 ? (
            <li className="lista-espera">{arquivadas ? "Nenhuma conversa arquivada." : "Nenhuma conversa ainda."}</li>
          ) : (
            conversas.map((conversa) => {
              const estadoArquivo = arquivoEstado[conversa.id];
              const rotuloArquivo = estadoArquivo === "feito"
                ? (arquivadas ? "Restaurada" : "Arquivada")
                : estadoArquivo === "andamento"
                  ? (arquivadas ? "Restaurando…" : "Arquivando…")
                  : (conversa.previa || "Sem mensagens");
              const nomeArquivo = estadoArquivo === "feito"
                ? (arquivadas ? `Restaurada ${conversa.titulo}` : `Arquivada ${conversa.titulo}`)
                : estadoArquivo === "andamento"
                  ? (arquivadas ? `Restaurando ${conversa.titulo}` : `Arquivando ${conversa.titulo}`)
                  : (arquivadas ? `Restaurar ${conversa.titulo}` : `Arquivar ${conversa.titulo}`);
              return (
              <li key={conversa.id} className={aberta?.id === conversa.id ? "item ativo" : "item"}>
                <button type="button" className="item-abrir" onClick={() => abrir(conversa.id)}>
                  <Icon nome="mensagem" />
                  <span className="item-texto">
                    <strong>{conversa.titulo}</strong>
                    <span className={copiado === conversa.id || estadoArquivo ? "item-aviso" : undefined}>
                      {copiado === conversa.id ? "Link copiado." : rotuloArquivo}
                    </span>
                  </span>
                </button>
                <div className="item-acoes">
                <button
                  type="button"
                  className={estadoArquivo === "feito" ? "feito" : undefined}
                  aria-busy={estadoArquivo === "andamento"}
                  aria-label={nomeArquivo}
                  disabled={Boolean(estadoArquivo)}
                  onClick={() => mudarArquivo(conversa.id)}
                >
                  <Icon nome={estadoArquivo === "feito" ? "check" : arquivadas ? "restaurar" : "arquivo"} />
                </button>
                <button
                  type="button"
                  className={copiado === conversa.id ? "copiado" : undefined}
                  aria-label={copiado === conversa.id ? `Link copiado de ${conversa.titulo}` : `Compartilhar ${conversa.titulo}`}
                  onClick={(event) => {
                    event.stopPropagation();
                    void compartilhar(conversa.id);
                  }}
                >
                  <Icon nome={copiado === conversa.id ? "check" : "compartilhar"} />
                </button>
                <button
                  type="button"
                  className={segurando === conversa.id ? "apagar segurando" : "apagar"}
                  aria-label={`Segure para apagar ${conversa.titulo}`}
                  onPointerDown={(event) => {
                    if (event.button !== 0) {
                      return;
                    }
                    segurarExclusao(conversa.id);
                    try {
                      event.currentTarget.setPointerCapture(event.pointerId);
                    } catch {
                      // O segurar segue pelo pointerup quando o navegador não entrega o ponteiro.
                    }
                  }}
                  onPointerUp={soltarExclusao}
                  onPointerCancel={soltarExclusao}
                  onKeyDown={(event) => {
                    if (event.repeat || (event.key !== "Enter" && event.key !== " ")) {
                      return;
                    }
                    event.preventDefault();
                    segurarExclusao(conversa.id);
                  }}
                  onKeyUp={(event) => {
                    if (event.key === "Enter" || event.key === " ") {
                      soltarExclusao();
                    }
                  }}
                  onBlur={soltarExclusao}
                  onContextMenu={(event) => event.preventDefault()}
                >
                  <span
                    className="enchimento"
                    style={{ transform: `scaleY(${segurando === conversa.id ? progresso : 0})` }}
                  />
                  <Icon nome="lixeira" />
                </button>
                </div>
              </li>
              );
            })
          )}
        </ul>
        <footer className="conta">
          <button
            type="button"
            className="quem"
            aria-label="Gerenciar plano"
            onClick={() => {
              setAvisoRenovacao("");
              setErroRenovacao("");
              setPainel(true);
            }}
          >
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
          <button type="button" className="texto" onClick={sair}>
            <Icon nome="sair" />
            Sair
          </button>
        </footer>
      </aside>
      {painel ? (
        <PainelPlano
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
          assinando={assinando}
          onAssinar={() => assinarPlano(setErro, setAssinando)}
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
              setAssinatura(await alterarRenovacao(manter));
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
      ) : null}
      {apagandoConta ? (
        <PainelApagar
          onFechar={() => setApagandoConta(false)}
          onApagada={() => {
            setApagandoConta(false);
            onLeave();
          }}
        />
      ) : null}
      <section className="conversa">
        <header className="barra">
          <button type="button" className="texto menu" aria-label="Conversas" onClick={() => setMenu((value) => !value)}>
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
                  value={tribunal}
                  disabled={enviando}
                  onChange={(event) => {
                    const codigo = event.target.value as CodigoTribunal;
                    const item = TRIBUNAIS.find((entrada) => entrada.codigo === codigo);
                    if (!item?.pronto) {
                      return;
                    }
                    setTribunal(codigo);
                    definirTribunal(codigo);
                  }}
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
            </div>
          )}
          {enviando ? (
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
              <p>O plano Teste custa R$ 1 por mês e inclui 15 mensagens.</p>
              <button type="button" className="acao" disabled={assinando} aria-busy={assinando} onClick={() => assinarPlano(setErro, setAssinando)}>
                {assinando ? <Esqueleto className="esqueleto-no-botao" /> : "Assinar"}
              </button>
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
            <button type="submit" disabled={ocupado || !podeEnviar} aria-busy={enviando}>
              {enviando ? "Enviando" : (
                <>
                  <Icon nome="enviar" />
                  Enviar
                </>
              )}
            </button>
          </div>
        </form>
      </section>
    </div>
  );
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

function PainelPlano({
  assinatura,
  confirmar,
  renovando,
  aviso,
  falha,
  assinando,
  onFechar,
  onAssinar,
  onApagar,
  onRenovar,
}: {
  assinatura: Assinatura | null | undefined;
  confirmar: boolean;
  renovando: "" | "manter" | "cancelar";
  aviso: string;
  falha: string;
  assinando: boolean;
  onFechar: () => void;
  onAssinar: () => void;
  onApagar: () => void;
  onRenovar: (manter: boolean) => void;
}) {
  const [conexao, setConexao] = useState<{ url: string; token: string } | null>(null);
  const [gerando, setGerando] = useState(false);
  const [erroConexao, setErroConexao] = useState("");
  const [copiado, setCopiado] = useState(false);
  const [falhaCopia, setFalhaCopia] = useState(false);
  const ate = assinatura ? dataPorExtenso(assinatura.ate) : "";
  const andamento = renovando === "manter" ? "Mantendo a renovação…" : renovando === "cancelar" ? "Cancelando a renovação…" : "";
  async function gerarConexao() {
    setErroConexao("");
    setCopiado(false);
    setFalhaCopia(false);
    setGerando(true);
    try {
      setConexao(await api<{ url: string; token: string }>("/conta/conexao", { method: "POST", body: "{}" }));
    } catch (error) {
      setErroConexao(error instanceof Error ? error.message : "Não foi possível gerar a conexão.");
    } finally {
      setGerando(false);
    }
  }
  return (
    <div className="painel" role="presentation" onClick={renovando ? undefined : onFechar}>
      <div
        className="painel-cartao"
        role="dialog"
        aria-labelledby="plano-titulo"
        aria-busy={renovando !== ""}
        onClick={(event) => event.stopPropagation()}
      >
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
            <p>O plano Teste custa R$ 1 por mês e inclui 15 mensagens.</p>
            <div className="painel-acoes">
              <button type="button" className="acao" disabled={assinando} aria-busy={assinando} onClick={onAssinar}>
                {assinando ? <Esqueleto className="esqueleto-no-botao" /> : "Assinar"}
              </button>
              <button type="button" className="secundario" onClick={onFechar}>Fechar</button>
            </div>
          </>
        )}
        {assinatura !== undefined ? (
          <div className="conexao">
            <p>Para consultar numa IA, sem instalar nada. A busca usa esta conta. O passo a passo está em <a href="/mcp">Como conectar</a>.</p>
            <button type="button" className="secundario" disabled={gerando || renovando !== ""} aria-busy={gerando} onClick={() => void gerarConexao()}>
              {gerando ? <Esqueleto className="esqueleto-no-botao" /> : "Gerar conexão"}
            </button>
            {erroConexao ? <p className="erro" role="alert">{erroConexao}</p> : null}
            {conexao ? (
              <>
                <p>Cole o endereço no Claude, no Cursor ou em outra IA. A autorização é Bearer e o token vale 90 dias.</p>
                <p className="conexao-valor">{conexao.url}</p>
                <p className="conexao-valor">{conexao.token}</p>
                <button
                  type="button"
                  className="secundario"
                  onClick={() => {
                    void copiarTexto(`URL\n${conexao.url}\n\nAuthorization: Bearer ${conexao.token}`).then((ok) => {
                      setCopiado(ok);
                      setFalhaCopia(!ok);
                    });
                  }}
                >
                  {copiado ? "Copiado" : "Copiar"}
                </button>
                {falhaCopia ? <p className="erro" role="alert">Não foi possível copiar. Selecione o endereço e o token acima.</p> : null}
              </>
            ) : null}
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

function assinarPlano(setErro: (value: string) => void, setAssinando: (value: boolean) => void) {
  setErro("");
  setAssinando(true);
  abrirCheckout()
    .catch((error) => {
      setErro(error instanceof Error ? error.message : "Não foi possível abrir o pagamento.");
    })
    .finally(() => setAssinando(false));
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
