import { FormEvent, useState } from "react";
import { Answer } from "./Answer";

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
  const [pergunta, setPergunta] = useState("");
  const [resposta, setResposta] = useState("");
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(false);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    const texto = pergunta.trim();
    if (!texto || enviando) {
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
        body: JSON.stringify({ pergunta: texto, sessao: sessionId() }),
      });
      const payload = (await response.json()) as { resposta?: string; erro?: string };
      if (!response.ok || payload.erro) {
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
    setResposta("");
    setErro("");
  }

  return (
    <main>
      <header>
        <p className="marca">Tribunal de Justiça de São Paulo</p>
        <h1>Jurisprudência</h1>
        <p className="linha">
          Pesquisa nos julgados publicados de segundo grau. A resposta cita o que a busca encontrou.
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
        <div className="acoes">
          <button type="submit" disabled={enviando || pergunta.trim().length === 0}>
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
        Pesquisa de julgados publicados. Não é parecer jurídico.
      </footer>
    </main>
  );
}
