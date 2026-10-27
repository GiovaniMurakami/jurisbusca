import { FormEvent, useEffect, useState } from "react";
import { api } from "./api";
import { Wordmark } from "./brand";
import { Icon } from "./icons";
import { BotaoTema } from "./modo";
import { Esqueleto } from "./Skeleton";

export function Confirmar({
  onEnter,
  onHome,
}: {
  onEnter: (email: string, termosAceitos?: boolean) => void;
  onHome: () => void;
}) {
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(true);
  const token = new URLSearchParams(window.location.search).get("token") || "";

  useEffect(() => {
    if (!token) {
      setEnviando(false);
      setErro("Este link não vale mais. Peça outro.");
      return;
    }
    api<{ email: string; termos?: { aceito: boolean } }>("/confirmar", {
      method: "POST",
      body: JSON.stringify({ token }),
    })
      .then((conta) => onEnter(conta.email, conta.termos ? conta.termos.aceito : true))
      .catch((error) => setErro(error instanceof Error ? error.message : "Não foi possível confirmar."))
      .finally(() => setEnviando(false));
  }, [onEnter, token]);

  return (
    <main className="entrada">
      <section className="cartao">
        <BotaoTema />
        <Wordmark />
        <h1>Confirmar e-mail</h1>
        {enviando ? <Esqueleto /> : null}
        {erro ? <p className="erro">{erro}</p> : <p className="linha">Estamos confirmando o e-mail desta conta.</p>}
        <button type="button" className="texto" onClick={onHome}>
          <Icon nome="casa" />
          Página inicial
        </button>
      </section>
    </main>
  );
}

export function Redefinir({
  onEnter,
  onHome,
}: {
  onEnter: (email: string, termosAceitos?: boolean) => void;
  onHome: () => void;
}) {
  const [password, setPassword] = useState("");
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(false);
  const token = new URLSearchParams(window.location.search).get("token") || "";

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setEnviando(true);
    setErro("");
    try {
      const conta = await api<{ email: string; termos?: { aceito: boolean } }>("/senha/redefinir", {
        method: "POST",
        body: JSON.stringify({ token, password }),
      });
      onEnter(conta.email, conta.termos ? conta.termos.aceito : true);
    } catch (error) {
      setErro(error instanceof Error ? error.message : "Não foi possível trocar a senha.");
    } finally {
      setEnviando(false);
    }
  }

  return (
    <main className="entrada">
      <form className="cartao" onSubmit={onSubmit}>
        <BotaoTema />
        <Wordmark />
        <h1>Senha nova</h1>
        <p className="linha">Escolha outra senha para esta conta. As sessões antigas se encerram.</p>
        <label htmlFor="senha-nova">Senha nova</label>
        <input
          id="senha-nova"
          type="password"
          autoComplete="new-password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          minLength={8}
          required
        />
        {erro ? <p className="erro">{erro}</p> : null}
        <button type="submit" disabled={enviando || !token} aria-busy={enviando}>
          {enviando ? (
            <>
              <span className="sr">Aguarde</span>
              <Esqueleto className="esqueleto-no-botao" />
            </>
          ) : (
            <>
              <Icon nome="cadeado" />
              Salvar senha
            </>
          )}
        </button>
        {!token ? <p className="erro">Este link não vale mais. Peça outro.</p> : null}
        <button type="button" className="texto" onClick={onHome}>
          <Icon nome="casa" />
          Página inicial
        </button>
      </form>
    </main>
  );
}

/** A conta criada com senha provisória escolhe a própria senha antes de usar o resto. */
export function TrocarSenha({
  email,
  onTrocada,
  onLeave,
}: {
  email: string;
  onTrocada: (termosAceitos: boolean) => void;
  onLeave: () => void;
}) {
  const [atual, setAtual] = useState("");
  const [nova, setNova] = useState("");
  const [repetida, setRepetida] = useState("");
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(false);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (nova !== repetida) {
      setErro("As duas senhas novas não são iguais.");
      return;
    }
    setEnviando(true);
    setErro("");
    try {
      const conta = await api<{ termos?: { aceito: boolean } }>("/conta/senha", {
        method: "POST",
        body: JSON.stringify({ atual, nova }),
      });
      onTrocada(conta.termos ? conta.termos.aceito : true);
    } catch (error) {
      setErro(error instanceof Error ? error.message : "Não foi possível trocar a senha.");
    } finally {
      setEnviando(false);
    }
  }

  return (
    <main className="entrada">
      <form className="cartao" onSubmit={onSubmit}>
        <BotaoTema />
        <Wordmark />
        <h1>Defina sua senha</h1>
        <p className="linha">A conta {email} foi criada com uma senha provisória. Escolha a sua para continuar.</p>
        <input type="email" autoComplete="username" value={email} readOnly hidden />
        <label htmlFor="senha-atual">Senha provisória</label>
        <input
          id="senha-atual"
          type="password"
          autoComplete="current-password"
          value={atual}
          onChange={(event) => setAtual(event.target.value)}
          required
        />
        <label htmlFor="senha-escolhida">Senha nova</label>
        <input
          id="senha-escolhida"
          type="password"
          autoComplete="new-password"
          value={nova}
          onChange={(event) => setNova(event.target.value)}
          minLength={8}
          required
        />
        <label htmlFor="senha-repetida">Repita a senha nova</label>
        <input
          id="senha-repetida"
          type="password"
          autoComplete="new-password"
          value={repetida}
          onChange={(event) => setRepetida(event.target.value)}
          minLength={8}
          required
        />
        {erro ? <p className="erro" role="alert">{erro}</p> : null}
        <button type="submit" disabled={enviando} aria-busy={enviando}>
          {enviando ? (
            <>
              <span className="sr">Aguarde</span>
              <Esqueleto className="esqueleto-no-botao" />
            </>
          ) : (
            <>
              <Icon nome="cadeado" />
              Salvar senha
            </>
          )}
        </button>
        <button type="button" className="texto" onClick={onLeave}>
          <Icon nome="sair" />
          Sair
        </button>
      </form>
    </main>
  );
}
