import { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import { guardarConvite } from "./billing";
import { limparCache } from "./cache";
import { Compartilhada } from "./Compartilhada";
import { Aceite, Conexao, Termos } from "./Documentos";
import { Privacidade } from "./Privacidade";
import { Confirmar, Redefinir, TrocarSenha } from "./Email";
import { Landing } from "./Landing";
import { Login } from "./Login";
import { medir } from "./medir";
import { EntrarNoPainel } from "./painel/Entrar";
import { Painel } from "./painel/Painel";
import { aplicarSeo } from "./seo";
import { EsqueletoAplicacao, EsqueletoEntrada } from "./Skeleton";
import { comTransicao } from "./transicao";
import { Workspace } from "./Workspace";

function usePath() {
  const [path, setPath] = useState(() => normalize(window.location.pathname));

  useEffect(() => {
    const onPop = () => {
      const seguinte = normalize(window.location.pathname);
      comTransicao(() => setPath(seguinte), "volta");
    };
    window.addEventListener("popstate", onPop);
    return () => window.removeEventListener("popstate", onPop);
  }, []);

  const go = useCallback((next: string) => {
    const path = normalize(next);
    if (normalize(window.location.pathname) !== path) {
      window.history.pushState({}, "", path);
    }
    comTransicao(() => setPath(path), "avanca");
  }, []);

  return { path, go };
}

function normalize(path: string) {
  if (path.length > 1 && path.endsWith("/")) {
    return path.slice(0, -1);
  }
  return path || "/";
}

export function App() {
  const { path, go } = usePath();
  const [email, setEmail] = useState("");
  const [termosAceitos, setTermosAceitos] = useState(true);
  const [trocarSenha, setTrocarSenha] = useState(false);
  const [estado, setEstado] = useState<"carregando" | "fora" | "dentro">("carregando");
  const [criarConta, setCriarConta] = useState(false);
  const aplicativo = path === "/entrar" || path === "/app";
  const compartilhada = path.startsWith("/c/") ? decodeURIComponent(path.slice(3)) : "";

  useEffect(() => {
    aplicarSeo(path);
  }, [path]);

  useEffect(() => {
    api<{ email: string; termos?: { aceito: boolean }; trocarSenha?: boolean }>("/me")
      .then((me) => {
        setEmail(me.email);
        setTermosAceitos(me.termos ? me.termos.aceito : true);
        setTrocarSenha(me.trocarSenha === true);
        setEstado("dentro");
      })
      .catch(() => setEstado((atual) => (atual === "carregando" ? "fora" : atual)));
  }, []);

  const sair = useCallback(() => {
    limparCache();
    setEmail("");
    setTermosAceitos(true);
    setEstado("fora");
    go("/");
  }, [go]);

  const exigirEntrada = useCallback(() => {
    limparCache();
    setEmail("");
    setEstado("fora");
    go("/entrar");
  }, [go]);

  const entrar = useCallback((conta: string, aceito = true, trocar = false) => {
    setEmail(conta);
    setTermosAceitos(aceito);
    setTrocarSenha(trocar);
    setEstado("dentro");
    go("/app");
  }, [go]);

  if (path === "/painel" || window.location.hostname.startsWith("dashboard.")) {
    if (estado === "carregando") {
      return <EsqueletoEntrada />;
    }
    const sairDoPainel = () => void api("/logout", { method: "POST" }).catch(() => undefined).finally(() => setEstado("fora"));
    if (estado === "fora") {
      return (
        <EntrarNoPainel
          onEnter={(conta, trocar) => {
            setEmail(conta);
            setTrocarSenha(trocar);
            setEstado("dentro");
          }}
        />
      );
    }
    if (trocarSenha) {
      return <TrocarSenha email={email} onTrocada={() => setTrocarSenha(false)} onLeave={sairDoPainel} />;
    }
    return <Painel email={email} onLeave={sairDoPainel} />;
  }
  if (compartilhada) {
    return <Compartilhada token={compartilhada} onHome={() => go("/")} />;
  }
  if (path === "/confirmar") {
    return <Confirmar onEnter={entrar} onHome={() => go("/")} />;
  }
  if (path === "/redefinir") {
    return <Redefinir onEnter={entrar} onHome={() => go("/")} />;
  }
  if (path === "/convite") {
    return <Convite onSeguir={() => go("/app")} />;
  }
  if (path === "/mcp") {
    return <Conexao onHome={() => go("/")} onAbrir={go} />;
  }
  if (path === "/termos") {
    return <Termos onHome={() => go("/")} onAbrir={go} />;
  }
  if (path === "/privacidade") {
    return <Privacidade onHome={() => go("/")} onAbrir={go} />;
  }
  if (!aplicativo) {
    return (
      <Landing
        dentro={estado === "dentro"}
        carregandoConta={estado === "carregando"}
        onEntrar={() => {
          if (estado !== "dentro") medir("entrar");
          setCriarConta(false);
          go(estado === "dentro" ? "/app" : "/entrar");
        }}
        onCriar={() => {
          if (estado !== "dentro") medir("comecar");
          setCriarConta(true);
          go(estado === "dentro" ? "/app" : "/entrar");
        }}
        onAbrir={go}
      />
    );
  }
  if (estado === "carregando") {
    return path === "/app" ? <EsqueletoAplicacao /> : <EsqueletoEntrada />;
  }
  if (estado === "fora") {
    return <Login criar={criarConta} onEnter={entrar} onHome={() => go("/")} onAbrir={go} />;
  }
  if (trocarSenha) {
    return (
      <TrocarSenha
        email={email}
        onTrocada={(aceito) => {
          setTrocarSenha(false);
          setTermosAceitos(aceito);
        }}
        onLeave={() => void api("/logout", { method: "POST" }).catch(() => undefined).finally(sair)}
      />
    );
  }
  if (!termosAceitos) {
    return <Aceite onAceito={() => setTermosAceitos(true)} onLeave={sair} onAbrir={go} />;
  }
  return <Workspace email={email} onLeave={sair} onUnauthorized={exigirEntrada} />;
}

/** O link do convite guarda o token e leva à aplicação; o convite é aceito quando a conta entra. */
function Convite({ onSeguir }: { onSeguir: () => void }) {
  useEffect(() => {
    const token = new URLSearchParams(window.location.search).get("token");
    if (token) {
      guardarConvite(token);
    }
    onSeguir();
  }, [onSeguir]);
  return <EsqueletoEntrada />;
}
