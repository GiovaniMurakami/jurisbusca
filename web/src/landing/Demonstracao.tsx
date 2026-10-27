import { useState } from "react";
import { Badge } from "@/components/badge";
import { Retrato } from "../brand";
import { citacao } from "../citacao";
import { Icon } from "../icons";

const ACORDAO = "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=17751757&cdForo=0&casChecked=true";
const EMBARGOS = "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=17878323&cdForo=0&casChecked=true";
const CITACAO = citacao(
  {
    processo: "1015366-43.2020.8.26.0008",
    classe: "Apelação Cível",
    relator: "Hertha Helena de Oliveira",
    orgao: "2ª Câmara de Direito Privado",
    data: "23/01/2024",
    ementa: "APELAÇÃO. ERRO MÉDICO.",
    link: ACORDAO,
  },
  "TJSP",
);

/** Uma conversa real, desenhada como a aplicação: a pergunta, a decisão citada e o recorte seguinte. */
export function Demonstracao() {
  const [copiada, setCopiada] = useState(false);

  function copiar() {
    navigator.clipboard
      ?.writeText(CITACAO)
      .then(() => {
        setCopiada(true);
        window.setTimeout(() => setCopiada(false), 1800);
      })
      .catch(() => undefined);
  }

  return (
    <figure className="demo" aria-label="Exemplo de conversa no JurisBusca">
      <div className="demo-barra" aria-hidden="true">
        <span />
        <span />
        <span />
        <small>jurisbusca.com.br/app</small>
      </div>
      <div className="demo-corpo">
        <p className="eu">Erro médico oftalmológico em apelação cível.</p>
        <div className="fala">
          <Retrato nome />
          <div className="ficha">
            <p className="demo-consulta">TJSP · Apelação Cível · erro médico oftalmológico</p>
            <p className="demo-processo">
              <strong>1015366-43.2020.8.26.0008</strong>
              <Badge variant="green" className="conferencia gap-1">
                <Icon nome="check" />
                Conferida
              </Badge>
            </p>
            <p>Apelação Cível · 2ª Câmara de Direito Privado · São Paulo</p>
            <p>Julgamento 23/01/2024 · Hertha Helena de Oliveira</p>
            <p className="demo-ementa">APELAÇÃO. ERRO MÉDICO.</p>
            <div className="demo-acoes">
              <a href={ACORDAO} target="_blank" rel="noreferrer">
                Abrir acórdão
                <Icon nome="externo" />
              </a>
              <button type="button" onClick={copiar} aria-live="polite">
                <Icon nome={copiada ? "check" : "copiar"} />
                {copiada ? "Citação copiada" : "Copiar citação"}
              </button>
            </div>
          </div>
        </div>
        <p className="eu">E os embargos desse processo?</p>
        <div className="fala">
          <Retrato nome />
          <div className="ficha">
            <p>Embargos de declaração no mesmo processo, julgamento 09/05/2024.</p>
            <div className="demo-acoes">
              <a href={EMBARGOS} target="_blank" rel="noreferrer">
                Abrir acórdão
                <Icon nome="externo" />
              </a>
            </div>
          </div>
        </div>
        <div className="demo-sugestoes" aria-label="Próximos passos">
          <span>Período</span>
          <span>Classe</span>
          <span>Expressão mais específica</span>
        </div>
      </div>
    </figure>
  );
}
