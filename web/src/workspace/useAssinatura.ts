import { useEffect, useState } from "react";
import { api } from "../api";
import type { Assinatura } from "../billing";
import { gravarCache, lerCache, revalidar } from "../cache";

/** O plano da conta. Volta do checkout com ?assinatura=ok e espera o webhook gravar o plano. */
export function useAssinatura(email: string, setErro: (texto: string) => void) {
  const [assinatura, setAssinatura] = useState<Assinatura | null | undefined>(
    () => lerCache<Assinatura | null>(`${email}:me`),
  );

  useEffect(() => {
    revalidar(`${email}:me`, () => api<{ assinatura: Assinatura | null }>("/me").then((me) => me.assinatura))
      .then(setAssinatura)
      .catch(() => setAssinatura((atual) => (atual === undefined ? null : atual)));
  }, [email]);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    if (params.get("assinatura") === "cancelada") {
      setErro("O pagamento foi cancelado.");
      window.history.replaceState({}, "", "/app");
      return;
    }
    if (params.get("assinatura") !== "ok") {
      return;
    }
    let tentativas = 0;
    const timer = window.setInterval(() => {
      tentativas += 1;
      api<{ assinatura: Assinatura | null }>("/me")
        .then((me) => {
          if (me.assinatura || tentativas >= 5) {
            window.clearInterval(timer);
            setAssinatura(me.assinatura);
            gravarCache(`${email}:me`, me.assinatura);
            window.history.replaceState({}, "", "/app");
          }
        })
        .catch(() => {
          if (tentativas >= 5) {
            window.clearInterval(timer);
          }
        });
    }, 1500);
    return () => window.clearInterval(timer);
  }, [email, setErro]);

  return [assinatura, setAssinatura] as const;
}
