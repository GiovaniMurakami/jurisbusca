import { ChangeEvent, FormEvent, useEffect, useRef, useState } from "react";
import { Answer } from "./Answer";
import { ApiError, Conversa, ConversaAberta, Mensagem, api } from "./api";
import { abrirCheckout, alterarRenovacao, type Assinatura } from "./billing";
import { Retrato, Wordmark } from "./brand";
import { extractFile } from "./extract";
import { Icon } from "./icons";
import { tocar } from "./sounds";
import { useDitado } from "./speech";
import { Esqueleto, EsqueletoFio, EsqueletoLista, EsqueletoPainel } from "./Skeleton";
import { definirTribunal, nomeTribunal, tribunalSalvo, TRIBUNAIS, type CodigoTribunal } from "./tribunais";

const SEGURAR_EXCLUSAO = 900;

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
  const [confirmarRenovacao, setConfirmarRenovacao] = useState(false);
  const [renovando, setRenovando] = useState<"" | "manter" | "cancelar">("");
  const [avisoRenovacao, setAvisoRenovacao] = useState("");
  const [erroRenovacao, setErroRenovacao] = useState("");
  const [tribunal, setTribunal] = useState<CodigoTribunal>(tribunalSalvo);
  const arquivoRef = useRef<HTMLInputElement>(null);
  const fimRef = useRef<HTMLDivElement>(null);
  const renovandoRef = useRef(false);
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

  async function abrir(id: string) {
    setErro("");
    soltarExclusao();
    setMenu(false);
    setPendente(null);
    setDestaque("");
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
    parar();
    setAberta(null);
    setPergunta("");
    setDocumento("");
    setArquivo("");
    setErro("");
    soltarExclusao();
    setMenu(false);
    setPendente(null);
    setDestaque("");
    if (arquivoRef.current) {
      arquivoRef.current.value = "";
    }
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

  async function enviar(event: FormEvent) {
    event.preventDefault();
    const texto = pergunta.trim();
    if ((!texto && !documento) || enviando || extraindo) {
      return;
    }
    parar();
    if (assinatura === null) {
      setErro("Assine o plano Teste para enviar mensagens. Ele custa R$ 1 por mês e não tem limite.");
      return;
    }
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
    try {
      let id = aberta?.id;
      if (!id) {
        const created = await api<Conversa>("/conversations", { method: "POST" });
        id = created.id;
        novaId = created.id;
      }
      const saved = await api<ConversaAberta>(`/conversations/${id}/messages`, {
        method: "POST",
        body: JSON.stringify({ pergunta: texto, documento, tribunal }),
      });
      setAberta(saved);
      setPendente(null);
      setDestaque(chave(saved.mensagens.length - 1));
      setConversas((current) => [saved, ...current.filter((item) => item.id !== saved.id)]);
      setDocumento("");
      setArquivo("");
      tocar("chega");
      if (arquivoRef.current) {
        arquivoRef.current.value = "";
      }
    } catch (error) {
      if (novaId) {
        await api(`/conversations/${novaId}`, { method: "DELETE" }).catch(() => undefined);
      }
      setPendente(null);
      setDestaque("");
      setPergunta(texto);
      if (error instanceof ApiError && error.status === 402) {
        setAssinatura(null);
      }
      fail(error, onUnauthorized, setErro);
    } finally {
      setEnviando(false);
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

  async function mudarArquivo(id: string) {
    const arquivar = !arquivadas;
    try {
      await api(`/conversations/${id}/arquivo`, {
        method: "POST",
        body: JSON.stringify({ arquivada: arquivar }),
      });
      setConversas((current) => current.filter((item) => item.id !== id));
      if (arquivar && aberta?.id === id) {
        nova();
      }
    } catch (error) {
      fail(error, onUnauthorized, setErro);
    }
  }

  async function compartilhar(id: string) {
    try {
      const payload = await api<{ token: string }>(`/conversations/${id}/compartilhar`, { method: "POST" });
      const url = `${window.location.origin}/c/${payload.token}`;
      try {
        await navigator.clipboard.writeText(url);
      } catch {
        setErro(`O link é ${url}`);
        return;
      }
      setCopiado(id);
      window.setTimeout(() => setCopiado((atual) => (atual === id ? "" : atual)), 2000);
    } catch (error) {
      fail(error, onUnauthorized, setErro);
    }
  }

  async function sair() {
    await api("/logout", { method: "POST" }).catch(() => undefined);
    onLeave();
  }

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
          <button type="button" onClick={nova}>
            <Icon nome="mais" />
            Nova conversa
          </button>
          <button type="button" className="filtro" aria-pressed={arquivadas} onClick={() => setArquivadas((atual) => !atual)}>
            <Icon nome={arquivadas ? "mensagem" : "arquivo"} />
            {arquivadas ? "Conversas" : "Arquivadas"}
          </button>
        </div>
        <ul className="lista">
          {carregando ? (
            <EsqueletoLista />
          ) : conversas.length === 0 ? (
            <li className="lista-espera">{arquivadas ? "Nenhuma conversa arquivada." : "Nenhuma conversa ainda."}</li>
          ) : (
            conversas.map((conversa) => (
              <li key={conversa.id} className={aberta?.id === conversa.id ? "item ativo" : "item"}>
                <button type="button" className="item-abrir" onClick={() => abrir(conversa.id)}>
                  <Icon nome="mensagem" />
                  <span className="item-texto">
                    <strong>{conversa.titulo}</strong>
                    <span>{conversa.previa || "Sem mensagens"}</span>
                  </span>
                </button>
                <div className="item-acoes">
                <button
                  type="button"
                  aria-label={arquivadas ? `Restaurar ${conversa.titulo}` : `Arquivar ${conversa.titulo}`}
                  onClick={() => mudarArquivo(conversa.id)}
                >
                  <Icon nome={arquivadas ? "restaurar" : "arquivo"} />
                </button>
                <button
                  type="button"
                  aria-label={copiado === conversa.id ? `Link copiado de ${conversa.titulo}` : `Compartilhar ${conversa.titulo}`}
                  onClick={() => compartilhar(conversa.id)}
                >
                  <Icon nome="compartilhar" />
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
            ))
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
              aberta?.titulo || "Assessor"
            )}
          </h1>
          <div className="barra-acoes">
            <label className="tribunal">
              <span className="sr">Tribunal</span>
              <select
                aria-label="Tribunal"
                value={tribunal}
                disabled={enviando}
                onChange={(event) => {
                  const codigo = event.target.value as CodigoTribunal;
                  setTribunal(codigo);
                  definirTribunal(codigo);
                }}
              >
                {TRIBUNAIS.map((item) => (
                  <option key={item.codigo} value={item.codigo}>
                    {item.nome}
                  </option>
                ))}
              </select>
            </label>
          </div>
        </header>
        <div className="fio">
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
                    <span className="sr">Assessor</span>
                    <Answer text={mensagem.texto} />
                  </div>
                </div>
              );
            })
          ) : (
            <div className="vazio">
              <Retrato grande nome />
              <h2>O que o tribunal já decidiu?</h2>
              <p>Escolha o tribunal e escreva, dite ou anexe uma petição. A sua mensagem fica à direita e a resposta chega à esquerda.</p>
            </div>
          )}
          {enviando ? (
            <div className="fala">
              <Retrato />
              <p className="espera" role="status">
                <span className="pontos" aria-hidden="true"><i /><i /><i /></span>
                {consultaEmAndamento(pendente, tribunal)}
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
              <p>O plano Teste custa R$ 1 por mês e libera mensagens ilimitadas.</p>
              <button type="button" className="acao" disabled={assinando} aria-busy={assinando} onClick={() => assinarPlano(setErro, setAssinando)}>
                {assinando ? <Esqueleto className="esqueleto-no-botao" /> : "Assinar"}
              </button>
            </div>
          ) : null}
          {erro ? <p className="erro">{erro}</p> : null}
          <textarea
            value={pergunta}
            onChange={(event) => setPergunta(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                event.currentTarget.form?.requestSubmit();
              }
            }}
            disabled={enviando}
            placeholder="Pergunte sobre um julgado"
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

function consultaEmAndamento(mensagem: Mensagem | null, tribunal: string): string {
  const corte = tribunal || "TJSP";
  const tema = mensagem?.texto.trim() ?? "";
  if (!tema || tema === "Arquivo anexado") {
    return `Consultando a petição no ${corte}`;
  }
  const curto = tema.length > 72 ? `${tema.slice(0, 69).trimEnd()}…` : tema;
  return `Consultando “${curto}” no ${corte}`;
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
  onRenovar: (manter: boolean) => void;
}) {
  const ate = assinatura ? dataPorExtenso(assinatura.ate) : "";
  const andamento = renovando === "manter" ? "Mantendo a renovação…" : renovando === "cancelar" ? "Cancelando a renovação…" : "";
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
                <button type="button" className={confirmar ? "acao" : "texto"} disabled={renovando !== ""} aria-busy={renovando === "cancelar"} onClick={() => onRenovar(false)}>
                  {renovando === "cancelar" ? <Esqueleto className="esqueleto-no-botao" /> : confirmar ? "Confirmar cancelamento" : "Cancelar renovação"}
                </button>
              ) : (
                <button type="button" className="acao" disabled={renovando !== ""} aria-busy={renovando === "manter"} onClick={() => onRenovar(true)}>
                  {renovando === "manter" ? <Esqueleto className="esqueleto-no-botao" /> : "Manter renovação"}
                </button>
              )}
              <button type="button" className="texto" disabled={renovando !== ""} onClick={onFechar}>Fechar</button>
            </div>
          </>
        ) : (
          <>
            <p>O plano Teste custa R$ 1 por mês e libera mensagens ilimitadas.</p>
            <div className="painel-acoes">
              <button type="button" className="acao" disabled={assinando} aria-busy={assinando} onClick={onAssinar}>
                {assinando ? <Esqueleto className="esqueleto-no-botao" /> : "Assinar"}
              </button>
              <button type="button" className="texto" onClick={onFechar}>Fechar</button>
            </div>
          </>
        )}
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
  setErro(error instanceof Error ? error.message : "Não foi possível concluir.");
}
