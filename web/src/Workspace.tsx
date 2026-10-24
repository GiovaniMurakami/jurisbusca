import { ChangeEvent, FormEvent, useEffect, useRef, useState } from "react";
import { Answer } from "./Answer";
import { ApiError, Conversa, ConversaAberta, Mensagem, api } from "./api";
import { Wordmark } from "./brand";
import { extractFile } from "./extract";
import { definirSom, somAtivo, tocar } from "./sounds";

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
  const [confirmar, setConfirmar] = useState(false);
  const [pendente, setPendente] = useState<Mensagem | null>(null);
  const [destaque, setDestaque] = useState("");
  const [som, setSom] = useState(somAtivo);
  const arquivoRef = useRef<HTMLInputElement>(null);
  const fimRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    api<{ conversas: Conversa[] }>("/conversations")
      .then((payload) => setConversas(payload.conversas))
      .catch((error) => fail(error, onUnauthorized, setErro));
  }, [onUnauthorized]);

  useEffect(() => {
    const reduzido = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    fimRef.current?.scrollIntoView({ block: "end", behavior: reduzido ? "auto" : "smooth" });
  }, [aberta, pendente, enviando]);

  async function abrir(id: string) {
    setErro("");
    setConfirmar(false);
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
    setAberta(null);
    setPergunta("");
    setDocumento("");
    setArquivo("");
    setErro("");
    setConfirmar(false);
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
    setEnviando(true);
    setErro("");
    setPergunta("");
    setPendente({
      papel: "user",
      texto: texto || "Arquivo anexado",
      quando: "agora",
      anexo: Boolean(documento),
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
        body: JSON.stringify({ pergunta: texto, documento }),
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
      fail(error, onUnauthorized, setErro);
    } finally {
      setEnviando(false);
    }
  }

  async function apagar() {
    if (!aberta) {
      return;
    }
    if (!confirmar) {
      setConfirmar(true);
      return;
    }
    const id = aberta.id;
    try {
      await api(`/conversations/${id}`, { method: "DELETE" });
      setConversas((current) => current.filter((item) => item.id !== id));
      nova();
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
            Nova conversa
          </button>
        </div>
        <ul className="lista">
          {conversas.map((conversa) => (
            <li key={conversa.id}>
              <button
                type="button"
                className={aberta?.id === conversa.id ? "item ativo" : "item"}
                onClick={() => abrir(conversa.id)}
              >
                <strong>{conversa.titulo}</strong>
                <span>{conversa.previa || "Sem mensagens"}</span>
              </button>
            </li>
          ))}
        </ul>
        <footer className="conta">
          <span>{email}</span>
          <button type="button" className="texto" onClick={sair}>
            Sair
          </button>
        </footer>
      </aside>
      <section className="conversa">
        <header className="barra">
          <button type="button" className="texto menu" onClick={() => setMenu((value) => !value)}>
            Conversas
          </button>
          <h1>{aberta?.titulo || "Assessor"}</h1>
          <div className="barra-acoes">
            <button
              type="button"
              className="texto"
              aria-pressed={som}
              onClick={() => {
                const proximo = !som;
                definirSom(proximo);
                setSom(proximo);
                if (proximo) {
                  tocar("chega");
                }
              }}
            >
              {som ? "Som" : "Mudo"}
            </button>
            {aberta ? (
              <button type="button" className="texto perigo" onClick={apagar}>
                {confirmar ? "Confirmar" : "Apagar"}
              </button>
            ) : null}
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
                  {mensagem.texto}
                  {mensagem.anexo ? <small>Arquivo anexado</small> : null}
                </p>
              ) : (
                <div className={`resposta${chega}`} key={id}>
                  <span className="sr">Assessor</span>
                  <Answer text={mensagem.texto} />
                </div>
              );
            })
          ) : (
            <div className="vazio">
              <h2>O que o tribunal já decidiu?</h2>
              <p>Escreva o tema ou anexe uma petição. A sua mensagem fica à direita e a resposta chega à esquerda.</p>
            </div>
          )}
          {enviando ? (
            <p className="espera" role="status">
              <span className="pontos" aria-hidden="true"><i /><i /><i /></span>
              Consultando o tribunal
            </p>
          ) : null}
          <div ref={fimRef} />
        </div>
        <form className="compositor" onSubmit={enviar}>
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
          <div className="acoes">
            <label className="anexo" htmlFor="arquivo">
              {extraindo ? "Lendo…" : arquivo || "Anexar"}
            </label>
            <input
              ref={arquivoRef}
              id="arquivo"
              type="file"
              accept=".pdf,.txt,application/pdf,text/plain"
              onChange={onFile}
            />
            <button type="submit" disabled={ocupado || !podeEnviar}>
              {enviando ? "Enviando" : "Enviar"}
            </button>
          </div>
        </form>
      </section>
    </div>
  );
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
