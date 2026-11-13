import { FormEvent, useState } from "react";
import { LabelInput } from "@/components/label-input";
import { api } from "../api";
import { Wordmark } from "../brand";
import { BotaoTema } from "../modo";

/** A entrada do painel: só e-mail e senha. Conta nova e senha esquecida ficam no site. */
export function EntrarNoPainel({ onEnter }: { onEnter: (email: string, trocarSenha: boolean) => void }) {
  const [email, setEmail] = useState("");
  const [senha, setSenha] = useState("");
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(false);

  async function entrar(event: FormEvent) {
    event.preventDefault();
    setEnviando(true);
    setErro("");
    try {
      const conta = await api<{ email: string; trocarSenha?: boolean }>("/login", {
        method: "POST",
        body: JSON.stringify({ email, password: senha }),
      });
      onEnter(conta.email, conta.trocarSenha === true);
    } catch (falha) {
      setErro(falha instanceof Error ? falha.message : "Não foi possível entrar.");
    } finally {
      setEnviando(false);
    }
  }

  return (
    <main className="entrada">
      <form className="cartao" onSubmit={entrar}>
        <BotaoTema />
        <Wordmark />
        <h1>Painel</h1>
        <p className="linha">Acesso restrito à equipe do JurisBusca.</p>
        <div className="campos-de-entrada">
          <LabelInput id="email" label="E-mail" type="email" autoComplete="username" value={email} onChange={(event) => setEmail(event.target.value)} required />
          <LabelInput
            id="senha"
            label="Senha"
            type="password"
            autoComplete="current-password"
            value={senha}
            onChange={(event) => setSenha(event.target.value)}
            minLength={8}
            required
          />
        </div>
        {erro ? <p className="erro" role="alert">{erro}</p> : null}
        <button type="submit" disabled={enviando} aria-busy={enviando}>
          {enviando ? "Entrando" : "Entrar"}
        </button>
      </form>
    </main>
  );
}
