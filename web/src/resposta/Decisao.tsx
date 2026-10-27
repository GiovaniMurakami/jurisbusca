import { useEffect, useState } from "react";
import { citacao, conferir, copiarTexto, lerDecisao, type Decisao } from "../citacao";
import { Icon } from "../icons";
import { openDecision } from "./inline";
import { Trecho } from "./Trecho";

export function BlocoDaDecisao({ texto, termos, tribunal, id }: { texto: string; termos: string[]; tribunal: string; id?: string }) {
  const decisao = lerDecisao(texto);
  return (
    <section className="decisao" id={id} tabIndex={id ? -1 : undefined}>
      <Trecho text={texto} termos={termos} />
      {decisao.processo ? <AcoesDaDecisao decisao={decisao} tribunal={tribunal} /> : null}
    </section>
  );
}

function AcoesDaDecisao({ decisao, tribunal }: { decisao: Decisao; tribunal: string }) {
  const [copia, setCopia] = useState<"" | "ok" | "erro">("");
  const conferencia = conferir(decisao, tribunal);

  useEffect(() => {
    if (!copia) {
      return;
    }
    const espera = window.setTimeout(() => setCopia(""), 2000);
    return () => window.clearTimeout(espera);
  }, [copia]);

  function copiar() {
    const link = decisao.link ? openDecision(decisao.link) : "";
    copiarTexto(citacao(decisao, tribunal, link)).then(
      () => setCopia("ok"),
      () => setCopia("erro"),
    );
  }

  return (
    <div className="decisao-acoes">
      {conferencia ? <Selo ok={conferencia.ok} motivo={conferencia.motivo} /> : null}
      <button type="button" className="decisao-copiar" onClick={copiar}>
        <Icon nome={copia === "ok" ? "check" : "copiar"} />
        <span aria-live="polite">
          {copia === "ok" ? "Citação copiada" : copia === "erro" ? "Não foi possível copiar" : "Copiar citação"}
        </span>
      </button>
    </div>
  );
}

export function Selo({ ok, motivo }: { ok: boolean; motivo: string }) {
  return (
    <span className={ok ? "conferencia conferencia-ok" : "conferencia conferencia-alerta"} title={motivo}>
      <Icon nome={ok ? "check" : "fechar"} />
      {ok ? "Conferida" : "Conferir"}
      <span className="sr">. {motivo}</span>
    </span>
  );
}
