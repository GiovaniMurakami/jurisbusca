import { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import { abrirCheckout, Plano } from "./billing";
import { Compartilhada } from "./Compartilhada";
import { Landing } from "./Landing";
import { Login } from "./Login";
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
  const [estado, setEstado] = useState<"carregando" | "fora" | "dentro">("carregando");
  const [aviso, setAviso] = useState("");
  const [assinando, setAssinando] = useState("");
  const [planos, setPlanos] = useState<Plano[]>([]);
  const [planosProntos, setPlanosProntos] = useState(false);
  const aplicativo = path === "/entrar" || path === "/app";
  const compartilhada = path.startsWith("/c/") ? decodeURIComponent(path.slice(3)) : "";

  useEffect(() => {
    api<{ planos: Plano[] }>("/planos")
      .then((payload) => {
        if (payload.planos.length) {
          setPlanos(payload.planos);
        }
      })
      .catch(() => {
        setPlanos([{ id: "teste", nome: "Teste", preco: "R$ 1,00", intervalo: "mês", ilimitado: true, mensagens: null }]);
      })
      .finally(() => setPlanosProntos(true));
  }, []);

  useEffect(() => {
    api<{ email: string }>("/me")
      .then((me) => {
        setEmail(me.email);
        setEstado("dentro");
      })
      .catch(() => setEstado("fora"));
  }, []);

  const sair = useCallback(() => {
    setEmail("");
    setEstado("fora");
    go("/");
  }, [go]);

  const exigirEntrada = useCallback(() => {
    setEmail("");
    setEstado("fora");
    go("/entrar");
  }, [go]);

  const entrar = useCallback((conta: string) => {
    setEmail(conta);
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
        onAssinar={assinar}
      />
    );
  }
  if (estado === "carregando") {
    return path === "/app" ? <EsqueletoAplicacao /> : <EsqueletoEntrada />;
  }
  if (estado === "fora") {
    return <Login onEnter={entrar} onHome={() => go("/")} />;
  }
  return <Workspace email={email} onLeave={sair} onUnauthorized={exigirEntrada} />;
}
