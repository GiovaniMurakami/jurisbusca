import { ChangeEvent, FormEvent, useRef, useState } from "react";
import { Answer } from "./Answer";
import { extractFile } from "./extract";

const API_URL = import.meta.env.VITE_API_URL ?? "";
const SESSION_KEY = "tjsp-sessao";

function sessionId(): string {
  const current = sessionStorage.getItem(SESSION_KEY);
  if (current && current.length >= 33) {
    return current;
  }
  const created = crypto.randomUUID();
  sessionStorage.setItem(SESSION_KEY, created);
  return created;
}

export function App() {
  const arquivoRef = useRef<HTMLInputElement>(null);
  const [pergunta, setPergunta] = useState("");
  const [documento, setDocumento] = useState("");
  const [arquivo, setArquivo] = useState("");
  const [resposta, setResposta] = useState("");
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [extraindo, setExtraindo] = useState(false);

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
      const nota = extracted.clipped
        ? `${file.name} · primeiros ${extracted.text.length} caracteres`
        : `${file.name} · ${extracted.text.length} caracteres`;
      setArquivo(nota);
    } catch (error) {
      setDocumento("");
      setArquivo("");
      event.target.value = "";
      setErro(error instanceof Error ? error.message : "Não consegui ler o arquivo.");
    } finally {
      setExtraindo(false);
    }
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    const texto = pergunta.trim();
    if ((!texto && !documento) || enviando || extraindo) {
      return;
    }
    if (!API_URL) {
      setErro("A página foi publicada sem o endereço da consulta.");
      return;
    }
    setEnviando(true);
    setErro("");
    setResposta("");
    try {
      const response = await fetch(API_URL, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({
          pergunta: texto,
          documento,
          sessao: sessionId(),
        }),
      });
      const payload = (await response.json()) as { resposta?: string; erro?: string };
      if (!response.ok || payload.erro) {
        sessionStorage.removeItem(SESSION_KEY);
        setErro(payload.erro || "A consulta não foi concluída.");
        return;
      }
      setResposta(payload.resposta || "A consulta voltou sem texto.");
    } catch {
      setErro("Não foi possível falar com a consulta.");
    } finally {
      setEnviando(false);
    }
  }

  function novaConversa() {
    sessionStorage.removeItem(SESSION_KEY);
    setPergunta("");
    setDocumento("");
    setArquivo("");
    setResposta("");
    setErro("");
    if (arquivoRef.current) {
      arquivoRef.current.value = "";
    }
  }

  const ocupado = enviando || extraindo;
  const podeEnviar = pergunta.trim().length > 0 || documento.length > 0;

  return (
    <main>
      <header>
        <p className="marca">Tribunal de Justiça de São Paulo</p>
        <h1>Jurisprudência</h1>
        <p className="linha">
          Pesquisa nos julgados publicados de segundo grau. Escreva a pergunta ou anexe um PDF com texto para a busca escolher os termos.
        </p>
      </header>
      <form onSubmit={onSubmit}>
        <label htmlFor="pergunta">Pergunta</label>
        <textarea
          id="pergunta"
          value={pergunta}
          onChange={(event) => setPergunta(event.target.value)}
          placeholder="Ex.: acórdãos de 2024 sobre erro médico em São Paulo"
          rows={5}
          maxLength={2000}
        />
        <div className="arquivo">
          <label className="anexo" htmlFor="arquivo">
            {extraindo ? "Lendo arquivo…" : "Anexar PDF ou texto"}
          </label>
          <input
            ref={arquivoRef}
            id="arquivo"
            type="file"
            accept=".pdf,.txt,application/pdf,text/plain"
            onChange={onFile}
          />
          {arquivo ? <p className="nota">{arquivo}</p> : null}
        </div>
        <div className="acoes">
          <button type="submit" disabled={ocupado || !podeEnviar}>
            {enviando ? "Consultando…" : "Consultar"}
          </button>
          <button type="button" className="secundario" onClick={novaConversa}>
            Nova conversa
          </button>
        </div>
      </form>
      {erro ? <p className="erro">{erro}</p> : null}
      {resposta ? <Answer text={resposta} /> : null}
      <footer>
        O arquivo é lido para escolher os termos da busca e não fica guardado. Não é parecer jurídico.
      </footer>
    </main>
  );
}
