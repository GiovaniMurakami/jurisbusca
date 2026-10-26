import { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import { abrirCheckout, Plano } from "./billing";
import { Compartilhada } from "./Compartilhada";
import { Aceite, Conexao, Privacidade, Termos } from "./Documentos";
import { Confirmar, Redefinir } from "./Email";
import { Landing } from "./Landing";
import { Login } from "./Login";
import { aplicarSeo } from "./seo";
import { EsqueletoAplicacao, EsqueletoEntrada } from "./Skeleton";
import { Workspace } from "./Workspace";

function usePath() {
  const [path, setPath] = useState(() => normalize(window.location.pathname));

  useEffect(() => {
    const onPop = () => setPath(normalize(window.location.pathname));
    window.addEventListener("popstate", onPop);
    return () => window.removeEventListener("popstate", onPop);
  }, []);

  const go = useCallback((next: string) => {
    const path = normalize(next);
    if (normalize(window.location.pathname) !== path) {
      window.history.pushState({}, "", path);
    }
    setPath(path);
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
  const [estado, setEstado] = useState<"carregando" | "fora" | "dentro">("carregando");
  const [aviso, setAviso] = useState("");
  const [assinando, setAssinando] = useState("");
  const [planos, setPlanos] = useState<Plano[]>([]);
  const [planosProntos, setPlanosProntos] = useState(false);
  const aplicativo = path === "/entrar" || path === "/app";
  const compartilhada = path.startsWith("/c/") ? decodeURIComponent(path.slice(3)) : "";

  useEffect(() => {
    aplicarSeo(path);
  }, [path]);

  useEffect(() => {
    api<{ planos: Plano[] }>("/planos")
      .then((payload) => {
        if (payload.planos.length) {
          setPlanos(payload.planos);
        }
      })
      .catch(() => {
        setPlanos([
          { id: "pro", nome: "Pro", preco: "R$ 79,00", intervalo: "mês", ilimitado: false, mensagens: 300 },
          { id: "premium", nome: "Premium", preco: "R$ 149,00", intervalo: "mês", ilimitado: true, mensagens: null },
        ]);
      })
      .finally(() => setPlanosProntos(true));
  }, []);

  useEffect(() => {
    api<{ email: string; termos?: { aceito: boolean } }>("/me")
      .then((me) => {
        setEmail(me.email);
        setTermosAceitos(me.termos ? me.termos.aceito : true);
        setEstado("dentro");
      })
      .catch(() => setEstado("fora"));
  }, []);

  const sair = useCallback(() => {
    setEmail("");
    setTermosAceitos(true);
    setEstado("fora");
    go("/");
  }, [go]);

  const exigirEntrada = useCallback(() => {
    setEmail("");
    setEstado("fora");
    go("/entrar");
  }, [go]);

  const entrar = useCallback((conta: string, aceito = true) => {
    setEmail(conta);
    setTermosAceitos(aceito);
    setEstado("dentro");
    go("/app");
  }, [go]);

  const assinar = useCallback((plano: string) => {
    if (estado !== "dentro") {
      go("/entrar");
      return;
    }
    setAviso("");
    setAssinando(plano);
    abrirCheckout(plano)
      .catch((error) => {
        setAviso(error instanceof Error ? error.message : "Não foi possível abrir o pagamento.");
      })
      .finally(() => setAssinando(""));
  }, [estado, go]);

  if (compartilhada) {
    return <Compartilhada token={compartilhada} onHome={() => go("/")} />;
  }
  if (path === "/confirmar") {
    return <Confirmar onEnter={entrar} onHome={() => go("/")} />;
  }
  if (path === "/redefinir") {
    return <Redefinir onEnter={entrar} onHome={() => go("/")} />;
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
        aviso={aviso}
        planos={planos}
        planosProntos={planosProntos}
        assinando={assinando}
        onEntrar={() => go(estado === "dentro" ? "/app" : "/entrar")}
        onAbrir={go}
        onAssinar={assinar}
      />
    );
  }
  if (estado === "carregando") {
    return path === "/app" ? <EsqueletoAplicacao /> : <EsqueletoEntrada />;
  }
  if (estado === "fora") {
    return <Login onEnter={entrar} onHome={() => go("/")} onAbrir={go} />;
  }
  if (!termosAceitos) {
    return <Aceite onAceito={() => setTermosAceitos(true)} onLeave={sair} onAbrir={go} />;
  }
  return <Workspace email={email} onLeave={sair} onUnauthorized={exigirEntrada} />;
}
