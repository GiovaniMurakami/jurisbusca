import { useState } from "react";
import { conferir, lerDecisao } from "../citacao";
import { Icon } from "../icons";
import { BlocoDaDecisao } from "./Decisao";

/** Linhas visíveis antes de Mostrar mais. */
const LINHAS = 5;

/** As outras decisões da busca ampla: uma linha por decisão, com o assunto, que abre ali mesmo. */
export function Amostra({ ocultas, termos, tribunal }: { ocultas: string[]; termos: string[]; tribunal: string }) {
  const [todas, setTodas] = useState(false);
  const visiveis = todas ? ocultas : ocultas.slice(0, LINHAS);
  const resto = ocultas.length - visiveis.length;
  const titulo = ocultas.length === 1 ? "Mais 1 decisão" : `Mais ${ocultas.length} decisões`;
  return (
    <section className="amostra-bloco" aria-label={titulo}>
      <p className="amostra-titulo">{titulo}</p>
      <ul className="amostra-lista">
        {visiveis.map((texto, index) => (
          <ItemDaAmostra key={`oculta-${index}`} texto={texto} termos={termos} tribunal={tribunal} />
        ))}
      </ul>
      {resto > 0 ? (
        <button type="button" className="amostra-mais" onClick={() => setTodas(true)}>
          Mostrar mais {resto}
        </button>
      ) : null}
    </section>
  );
}

function ItemDaAmostra({ texto, termos, tribunal }: { texto: string; termos: string[]; tribunal: string }) {
  const [aberta, setAberta] = useState(false);
  const decisao = lerDecisao(texto);
  if (!decisao.processo) {
    return (
      <li>
        <BlocoDaDecisao texto={texto} termos={termos} tribunal={tribunal} />
      </li>
    );
  }
  const conferencia = conferir(decisao, tribunal);
  return (
    <li>
      <details className="amostra-item" onToggle={(event) => setAberta(event.currentTarget.open)}>
        <summary>
          <span className="amostra-cabeca">
            <strong>{decisao.processo}</strong>
            {conferencia && !conferencia.ok ? (
              <span className="amostra-alerta" title={conferencia.motivo}>
                <Icon nome="fechar" />
                <span className="sr">Conferir: {conferencia.motivo}</span>
              </span>
            ) : null}
            {decisao.data ? <span className="amostra-data">{decisao.data}</span> : null}
          </span>
          {decisao.ementa ? <span className="amostra-ementa">{decisao.ementa.replace(/^[\s*"“”'«»]+/, "")}</span> : null}
        </summary>
        {aberta ? <BlocoDaDecisao texto={texto} termos={termos} tribunal={tribunal} resumida /> : null}
      </details>
    </li>
  );
}
