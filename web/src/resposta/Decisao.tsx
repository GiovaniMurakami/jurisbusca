import { useEffect, useState } from "react";
import { badgeVariants } from "@/components/badge";
import { cn } from "@/lib/utils";
import { citacao, conferir, copiarTexto, lerDecisao, semCampos, type Conferencia, type Decisao } from "../citacao";
import { Icon } from "../icons";
import { Dica } from "./Dica";
import { DecisionLink, openDecision } from "./inline";
import { Trecho } from "./Trecho";

/** A decisão: o número com o selo, os dados numa linha, a ementa inteira e o acórdão. Resumida, a linha da amostra já mostra o número. */
export function BlocoDaDecisao({
  texto,
  termos,
  tribunal,
  id,
  resumida = false,
}: {
  texto: string;
  termos: string[];
  tribunal: string;
  id?: string;
  resumida?: boolean;
}) {
  const decisao = lerDecisao(texto);
  if (!decisao.processo) {
    return (
      <section className="decisao" id={id} tabIndex={id ? -1 : undefined}>
        <Trecho text={texto} termos={termos} />
      </section>
    );
  }
  const conferencia = conferir(decisao, tribunal);
  const dados = [decisao.classe, decisao.orgao, decisao.relator, decisao.data].filter(Boolean).join(" · ");
  return (
    <section className="decisao" id={id} tabIndex={id ? -1 : undefined}>
      {resumida ? null : (
        <p className="decisao-topo">
          <strong>{decisao.processo}</strong>
          {conferencia ? <Selo conferencia={conferencia} tribunal={tribunal} /> : null}
        </p>
      )}
      {dados || (resumida && conferencia) ? (
        <p className="decisao-dados">
          {resumida && conferencia ? <Selo conferencia={conferencia} tribunal={tribunal} /> : null}
          {dados}
        </p>
      ) : null}
      <Trecho text={semCampos(texto)} termos={termos} />
      <AcoesDaDecisao decisao={decisao} tribunal={tribunal} />
    </section>
  );
}

function AcoesDaDecisao({ decisao, tribunal }: { decisao: Decisao; tribunal: string }) {
  const [copia, setCopia] = useState<"" | "ok" | "erro">("");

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

  const rotulo = copia === "ok" ? "Citação copiada" : copia === "erro" ? "Não foi possível copiar" : "Copiar citação";
  return (
    <div className="decisao-acoes">
      {decisao.link ? <DecisionLink href={decisao.link} /> : null}
      <button type="button" className="decisao-copiar" data-estado={copia || undefined} onClick={copiar} aria-label={rotulo} title={rotulo}>
        <Icon nome={copia === "ok" ? "check" : "copiar"} />
        {copia ? <span aria-live="polite">{copia === "ok" ? "Copiada" : "Não copiou"}</span> : null}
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
  const classe = cn(badgeVariants({ variant: conferencia.ok ? "green" : "amber" }), "conferencia gap-1");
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
