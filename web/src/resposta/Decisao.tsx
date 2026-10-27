import { useEffect, useState } from "react";
import { citacao, conferir, copiarTexto, lerDecisao, type Conferencia, type Decisao } from "../citacao";
import { Icon } from "../icons";
import { Dica } from "./Dica";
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
      {conferencia ? <Selo conferencia={conferencia} tribunal={tribunal} /> : null}
      <button type="button" className="decisao-copiar" onClick={copiar}>
        <Icon nome={copia === "ok" ? "check" : "copiar"} />
        <span aria-live="polite">
          {copia === "ok" ? "Citação copiada" : copia === "erro" ? "Não foi possível copiar" : "Copiar citação"}
        </span>
      </button>
    </div>
  );
}

/** O selo da conferência. Com dica, explica cada verificação; dentro de outra dica, fica estático. */
export function Selo({
  conferencia,
  tribunal,
  estatico = false,
}: {
  conferencia: Conferencia;
  tribunal: string;
  estatico?: boolean;
}) {
  const classe = conferencia.ok ? "conferencia conferencia-ok" : "conferencia conferencia-alerta";
  const rotulo = (
    <>
      <Icon nome={conferencia.ok ? "check" : "fechar"} />
      {conferencia.ok ? "Conferida" : "Conferir"}
    </>
  );
  if (estatico) {
    return (
      <span className={classe} title={conferencia.motivo}>
        {rotulo}
        <span className="sr">. {conferencia.motivo}</span>
      </span>
    );
  }
  return (
    <Dica className={classe} rotulo={rotulo}>
      <strong className="dica-titulo">{conferencia.ok ? "Conferida pelo JurisBusca" : "Conferir antes de citar"}</strong>
      <ul className="dica-itens">
        {conferencia.itens.map((item) => (
          <li key={item.texto} className={item.ok ? "certo" : "falha"}>
            {item.texto}
          </li>
        ))}
      </ul>
      <span className="dica-nota">
        É uma conferência da forma da citação no {tribunal}: número e endereço. O que a decisão diz está no acórdão.
      </span>
    </Dica>
  );
}
