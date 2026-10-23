import { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import { Landing } from "./Landing";
import { Login } from "./Login";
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
  const aplicativo = path === "/entrar" || path === "/app";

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
    go("/entrar");
  }, [go]);

  const entrar = useCallback((conta: string) => {
    setEmail(conta);
    setEstado("dentro");
    go("/app");
  }, [go]);

  if (!aplicativo) {
    return <Landing dentro={estado === "dentro"} onEntrar={() => go(estado === "dentro" ? "/app" : "/entrar")} />;
  }
  if (estado === "carregando") {
    return <main className="entrada"><p className="linha">Carregando</p></main>;
  }
  if (estado === "fora") {
    return <Login onEnter={entrar} onHome={() => go("/")} />;
  }
  return <Workspace email={email} onLeave={sair} onUnauthorized={sair} />;
}
