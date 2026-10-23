import { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import { Login } from "./Login";
import { Workspace } from "./Workspace";

export function App() {
  const [email, setEmail] = useState("");
  const [estado, setEstado] = useState<"carregando" | "fora" | "dentro">("carregando");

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
  }, []);

  if (estado === "carregando") {
    return <main className="entrada"><p className="linha">Carregando</p></main>;
  }
  if (estado === "fora") {
    return (
      <Login
        onEnter={(conta) => {
          setEmail(conta);
          setEstado("dentro");
        }}
      />
    );
  }
  return <Workspace email={email} onLeave={sair} onUnauthorized={sair} />;
}
