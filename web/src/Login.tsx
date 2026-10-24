import { FormEvent, useState } from "react";
import { api } from "./api";
import { Wordmark } from "./brand";
import { Icon } from "./icons";
import { Esqueleto } from "./Skeleton";
import { BotaoTema } from "./modo";

export function Login({
  onEnter,
  onHome,
  onAbrir,
}: {
  onEnter: (email: string, termosAceitos?: boolean) => void;
  onHome: () => void;
  onAbrir: (path: string) => void;
}) {
  const [criar, setCriar] = useState(false);
  const [aceite, setAceite] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(false);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setEnviando(true);
    setErro("");
    try {
      const account = await api<{ email: string; termos?: { aceito: boolean } }>(criar ? "/signup" : "/login", {
        method: "POST",
        body: JSON.stringify(criar ? { email, password, aceite } : { email, password }),
      });
      onEnter(account.email, account.termos ? account.termos.aceito : true);
    } catch (error) {
      setErro(error instanceof Error ? error.message : "Não foi possível entrar.");
    } finally {
      setEnviando(false);
    }
  }

  return (
    <main className="entrada">
      <form className="cartao" onSubmit={onSubmit}>
        <BotaoTema />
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
        {criar ? (
          <label className="aceite" htmlFor="aceite">
            <input
              id="aceite"
              type="checkbox"
              checked={aceite}
              onChange={(event) => setAceite(event.target.checked)}
              required
            />
            <span>
              Li e aceito os{" "}
              <a href="/termos" onClick={(event) => abrir(event, "/termos")}>termos de uso</a>
              {" "}e a{" "}
              <a href="/privacidade" onClick={(event) => abrir(event, "/privacidade")}>política de privacidade</a>.
            </span>
          </label>
        ) : null}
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

  function abrir(event: { preventDefault: () => void; stopPropagation: () => void }, path: string) {
    event.preventDefault();
    event.stopPropagation();
    onAbrir(path);
  }
}
