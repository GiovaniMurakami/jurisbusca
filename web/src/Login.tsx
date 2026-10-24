import { FormEvent, useState } from "react";
import { api } from "./api";
import { Wordmark } from "./brand";
import { Icon } from "./icons";
import { Esqueleto } from "./Skeleton";

export function Login({
  onEnter,
  onHome,
}: {
  onEnter: (email: string) => void;
  onHome: () => void;
}) {
  const [criar, setCriar] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(false);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setEnviando(true);
    setErro("");
    try {
      const account = await api<{ email: string }>(criar ? "/signup" : "/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      onEnter(account.email);
    } catch (error) {
      setErro(error instanceof Error ? error.message : "Não foi possível entrar.");
    } finally {
      setEnviando(false);
    }
  }

  return (
    <main className="entrada">
      <form className="cartao" onSubmit={onSubmit}>
        <Wordmark />
        <h1>{criar ? "Criar conta" : "Entrar"}</h1>
        <p className="linha">O assessor de jurisprudência. A conversa fica na sua conta.</p>
        <label htmlFor="email">E-mail</label>
        <input
          id="email"
          type="email"
          autoComplete="username"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          required
        />
        <label htmlFor="senha">Senha</label>
        <input
          id="senha"
          type="password"
          autoComplete={criar ? "new-password" : "current-password"}
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          minLength={8}
          required
        />
        {erro ? <p className="erro">{erro}</p> : null}
        <button type="submit" disabled={enviando} aria-busy={enviando}>
          {enviando ? (
            <>
              <span className="sr">Aguarde</span>
              <Esqueleto className="esqueleto-no-botao" />
            </>
          ) : (
            <>
              <Icon nome={criar ? "mais" : "entrada"} />
              {criar ? "Criar conta" : "Entrar"}
            </>
          )}
        </button>
        <button
          type="button"
          className="texto"
          onClick={() => {
            setCriar((value) => !value);
            setErro("");
          }}
        >
          <Icon nome={criar ? "entrada" : "mais"} />
          {criar ? "Já tenho conta" : "Criar conta"}
        </button>
        <button type="button" className="texto" onClick={onHome}>
          <Icon nome="casa" />
          Página inicial
        </button>
      </form>
    </main>
  );
}
