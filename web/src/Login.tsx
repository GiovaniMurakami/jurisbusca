import { FormEvent, useEffect, useState } from "react";
import { AnimatedCheckbox } from "@/components/animated-checkbox";
import { LabelInput } from "@/components/label-input";
import { api } from "./api";
import { Wordmark } from "./brand";
import { cortesiaGuardada, esquecerCortesia, mensagensDaCortesia } from "./cortesia";
import { Icon } from "./icons";
import { origemDoCadastro } from "./medir";
import { Esqueleto } from "./Skeleton";
import { BotaoTema } from "./modo";

export function Login({
  onEnter,
  criar: criarNoInicio = false,
  onHome,
  onAbrir,
}: {
  criar?: boolean;
  onEnter: (email: string, termosAceitos?: boolean, trocarSenha?: boolean) => void;
  onHome: () => void;
  onAbrir: (path: string) => void;
}) {
  const [criar, setCriar] = useState(criarNoInicio);
  const [esqueci, setEsqueci] = useState(false);
  const [aviso, setAviso] = useState("");
  const [aceite, setAceite] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [cortesia] = useState(cortesiaGuardada);
  const [presente, setPresente] = useState<number | null>(null);

  useEffect(() => {
    if (cortesia) {
      void mensagensDaCortesia(cortesia).then(setPresente);
    }
  }, [cortesia]);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (criar && !esqueci && !aceite) {
      setErro("Aceite os termos de uso e a política de privacidade para criar a conta.");
      return;
    }
    setEnviando(true);
    setErro("");
    setAviso("");
    try {
      if (esqueci) {
        await api("/senha/esqueci", { method: "POST", body: JSON.stringify({ email }) });
        setAviso("Se houver uma conta com este e-mail, enviamos o link para escolher outra senha.");
        return;
      }
      if (criar) {
        const extra = presente ? { cortesia } : {};
        await api("/signup", { method: "POST", body: JSON.stringify({ email, password, aceite, origem: origemDoCadastro(), ...extra }) });
        if (presente) {
          esquecerCortesia();
        }
        setAviso(`Enviamos um link de confirmação para ${email}. Abra esse e-mail para entrar.`);
        return;
      }
      const account = await api<{ email: string; termos?: { aceito: boolean }; trocarSenha?: boolean }>("/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      onEnter(account.email, account.termos ? account.termos.aceito : true, account.trocarSenha === true);
    } catch (error) {
      setErro(error instanceof Error ? error.message : "Não foi possível entrar.");
    } finally {
      setEnviando(false);
    }
  }

  async function reenviar() {
    setEnviando(true);
    setErro("");
    try {
      await api("/email/reenviar", { method: "POST", body: JSON.stringify({ email }) });
      setAviso(`Se a conta ainda não foi confirmada, enviamos outro link para ${email}.`);
    } catch (error) {
      setErro(error instanceof Error ? error.message : "Não foi possível enviar o e-mail.");
    } finally {
      setEnviando(false);
    }
  }

  return (
    <main className="entrada">
      <form className="cartao" onSubmit={onSubmit}>
        <BotaoTema />
        <Wordmark />
        <h1>{esqueci ? "Esqueci a senha" : criar ? "Criar conta" : "Entrar"}</h1>
        <p className="linha">
          {esqueci
            ? "Enviamos um link se este e-mail tiver conta."
            : "JurisBusca. A conversa fica na sua conta."}
        </p>
        {criar && !esqueci && presente ? (
          <p className="cortesia-aviso">
            <Icon nome="presente" />
            Seu convite dá {presente} mensagens grátis no primeiro mês.
          </p>
        ) : null}
        <div className="campos-de-entrada">
          <LabelInput
            id="email"
            label="E-mail"
            type="email"
            autoComplete="username"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
          />
          {esqueci ? null : (
            <LabelInput
              id="senha"
              label="Senha"
              type="password"
              autoComplete={criar ? "new-password" : "current-password"}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              minLength={8}
              required
            />
          )}
        </div>
        {criar && !esqueci ? (
          <AnimatedCheckbox className="aceite-caixa" checked={aceite} onCheckedChange={setAceite} strike={false}>
            Li e aceito os{" "}
            <a href="/termos" onClick={(event) => abrir(event, "/termos")}>termos de uso</a>
            {" "}e a{" "}
            <a href="/privacidade" onClick={(event) => abrir(event, "/privacidade")}>política de privacidade</a>.
          </AnimatedCheckbox>
        ) : null}
        {aviso ? <p className="linha">{aviso}</p> : null}
        {erro ? <p className="erro">{erro}</p> : null}
        <button type="submit" disabled={enviando} aria-busy={enviando}>
          {enviando ? (
            <>
              <span className="sr">Aguarde</span>
              <Esqueleto className="esqueleto-no-botao" />
            </>
          ) : (
            <>
              <Icon nome={esqueci ? "cadeado" : criar ? "mais" : "entrada"} />
              {esqueci ? "Enviar link" : criar ? "Criar conta" : "Entrar"}
            </>
          )}
        </button>
        {criar && aviso ? (
          <button type="button" className="texto" onClick={reenviar} disabled={enviando}>
            <Icon nome="mensagem" />
            Enviar o link de novo
          </button>
        ) : null}
        {criar || esqueci ? null : (
          <button
            type="button"
            className="texto"
            onClick={() => {
              setEsqueci(true);
              setErro("");
              setAviso("");
            }}
          >
            <Icon nome="cadeado" />
            Esqueci a senha
          </button>
        )}
        <button
          type="button"
          className="texto"
          onClick={() => {
            setCriar((value) => (esqueci ? false : !value));
            setEsqueci(false);
            setErro("");
            setAviso("");
          }}
        >
          <Icon nome={criar && !esqueci ? "entrada" : "mais"} />
          {criar && !esqueci ? "Já tenho conta" : esqueci ? "Voltar para entrar" : "Criar conta"}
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
