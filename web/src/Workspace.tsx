import { ChangeEvent, FormEvent, useEffect, useRef, useState } from "react";
import { Answer } from "./Answer";
import { ApiError, Conversa, ConversaAberta, Mensagem, api } from "./api";
import { abrirCheckout, type Assinatura } from "./billing";
import { Retrato, Wordmark } from "./brand";
import { extractFile } from "./extract";
import { Icon } from "./icons";
import { definirSom, somAtivo, tocar } from "./sounds";
import { useDitado } from "./speech";
import { definirTribunal, nomeTribunal, tribunalSalvo, TRIBUNAIS, type CodigoTribunal } from "./tribunais";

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
  const [aberta, setAberta] = useState<ConversaAberta | null>(null);
  const [pergunta, setPergunta] = useState("");
  const [documento, setDocumento] = useState("");
  const [arquivo, setArquivo] = useState("");
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [extraindo, setExtraindo] = useState(false);
  const [menu, setMenu] = useState(false);
  const [carregando, setCarregando] = useState(true);
  const [confirmar, setConfirmar] = useState("");
  const [pendente, setPendente] = useState<Mensagem | null>(null);
  const [destaque, setDestaque] = useState("");
  const [som, setSom] = useState(somAtivo);
  const [assinatura, setAssinatura] = useState<Assinatura | null | undefined>(undefined);
  const [tribunal, setTribunal] = useState<CodigoTribunal>(tribunalSalvo);
  const arquivoRef = useRef<HTMLInputElement>(null);
  const fimRef = useRef<HTMLDivElement>(null);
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

  useEffect(() => {
    api<{ conversas: Conversa[] }>("/conversations")
      .then((payload) => setConversas(payload.conversas))
      .catch((error) => fail(error, onUnauthorized, setErro))
      .finally(() => setCarregando(false));
  }, [onUnauthorized]);

  useEffect(() => {
    const reduzido = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    fimRef.current?.scrollIntoView({ block: "end", behavior: reduzido ? "auto" : "smooth" });
  }, [aberta, pendente, enviando]);

  async function abrir(id: string) {
    setErro("");
    setConfirmar("");
    setMenu(false);
    setPendente(null);
    setDestaque("");
    try {
      setAberta(await api<ConversaAberta>(`/conversations/${id}`));
    } catch (error) {
      fail(error, onUnauthorized, setErro);
    }
  }

  function nova() {
    parar();
    setAberta(null);
    setPergunta("");
    setDocumento("");
    setArquivo("");
    setErro("");
    setConfirmar("");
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
    try {
      let id = aberta?.id;
      if (!id) {
        const created = await api<Conversa>("/conversations", { method: "POST" });
        id = created.id;
        setConversas((current) => [created, ...current.filter((item) => item.id !== created.id)]);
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

  async function apagar(id: string) {
    if (confirmar !== id) {
      setConfirmar(id);
      return;
    }
    try {
      await api(`/conversations/${id}`, { method: "DELETE" });
      setConversas((current) => current.filter((item) => item.id !== id));
      setConfirmar("");
      if (aberta?.id === id) {
        nova();
      }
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
      <aside className={menu ? "aberta" : ""}>
        <div className="lado-topo">
          <Wordmark />
          <button type="button" onClick={nova}>
            <Icon nome="mais" />
            Nova conversa
          </button>
        </div>
        <ul className="lista">
          {carregando ? (
            <li className="lista-espera" role="status">
              <span className="pontos" aria-hidden="true"><i /><i /><i /></span>
              Carregando conversas
            </li>
          ) : (
            conversas.map((conversa) => (
              <li key={conversa.id} className={aberta?.id === conversa.id ? "item ativo" : "item"}>
                <button
                  type="button"
                  className={confirmar === conversa.id ? "apagar confirmar" : "apagar"}
                  aria-label={confirmar === conversa.id ? `Confirmar exclusão de ${conversa.titulo}` : `Apagar ${conversa.titulo}`}
                  onClick={() => apagar(conversa.id)}
                >
                  <Icon nome="lixeira" />
                </button>
                <button type="button" className="item-abrir" onClick={() => abrir(conversa.id)}>
                  <Icon nome="mensagem" />
                  <span className="item-texto">
                    <strong>{conversa.titulo}</strong>
                    <span>{conversa.previa || "Sem mensagens"}</span>
                  </span>
                </button>
              </li>
            ))
          )}
        </ul>
        <footer className="conta">
          <span className="quem">
            <Icon nome="pessoa" />
            {email}
          </span>
          <button type="button" className="texto" onClick={sair}>
            <Icon nome="sair" />
            Sair
          </button>
        </footer>
      </aside>
      <section className="conversa">
        <header className="barra">
          <button type="button" className="texto menu" onClick={() => setMenu((value) => !value)}>
            <Icon nome="menu" />
            Conversas
          </button>
          <h1>{aberta?.titulo || "Assessor"}</h1>
          <div className="barra-acoes">
            <button
              type="button"
              className="texto"
              aria-pressed={som}
              aria-label={som ? "Desligar o som" : "Ligar o som"}
              onClick={() => {
                const proximo = !som;
                definirSom(proximo);
                setSom(proximo);
                if (proximo) {
                  tocar("chega");
                }
              }}
            >
              <Icon nome={som ? "som" : "mudo"} />
            </button>
          </div>
        </header>
        <div className="fio">
          {mensagens.length ? (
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
                Consultando o tribunal
              </p>
            </div>
          ) : null}
          <div ref={fimRef} />
        </div>
        <form className="compositor" onSubmit={enviar}>
          {assinatura === null ? (
            <div className="aviso-plano">
              <p>O plano Teste custa R$ 1 por mês e libera mensagens ilimitadas.</p>
              <button type="button" className="acao" onClick={() => assinar(setErro)}>
                Assinar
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
                {extraindo ? "Lendo…" : arquivo || "Anexar"}
              </label>
              <input
                ref={arquivoRef}
                id="arquivo"
                type="file"
                accept=".pdf,.txt,application/pdf,text/plain"
                onChange={onFile}
              />
            </div>
            <button type="submit" disabled={ocupado || !podeEnviar}>
              <Icon nome="enviar" />
              {enviando ? "Enviando" : "Enviar"}
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}

function assinar(setErro: (value: string) => void) {
  setErro("");
  abrirCheckout().catch((error) => {
    setErro(error instanceof Error ? error.message : "Não foi possível abrir o pagamento.");
  });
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
