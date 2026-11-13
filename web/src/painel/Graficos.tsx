export type Ponto = { dia: string } & Partial<Record<"visita" | "comecar" | "entrar" | "planos" | "checkout" | "cadastros" | "mensagens", number>>;

const ALTURA = 120;

function diaCurto(dia: string): string {
  const [, mes, d] = dia.split("-");
  return `${d}/${mes}`;
}

/** Colunas por dia de uma série. A coluna mostra o número no ponteiro e no foco. */
export function Colunas({ pontos, campo, rotulo }: { pontos: Ponto[]; campo: keyof Omit<Ponto, "dia">; rotulo: string }) {
  const maior = Math.max(1, ...pontos.map((ponto) => ponto[campo] ?? 0));
  const largura = 100 / Math.max(pontos.length, 1);
  const total = pontos.reduce((soma, ponto) => soma + (ponto[campo] ?? 0), 0);
  return (
    <figure className="dash-colunas" aria-label={`${rotulo}: ${total} no período`}>
      <figcaption>
        <span>{rotulo}</span>
        <strong>{total.toLocaleString("pt-BR")}</strong>
      </figcaption>
      <svg viewBox={`0 0 100 ${ALTURA}`} preserveAspectRatio="none" role="img" aria-hidden="true">
        {pontos.map((ponto, indice) => {
          const valor = ponto[campo] ?? 0;
          const altura = (valor / maior) * (ALTURA - 4);
          return (
            <rect
              key={ponto.dia}
              x={indice * largura + largura * 0.15}
              y={ALTURA - altura}
              width={largura * 0.7}
              height={Math.max(altura, valor ? 1.5 : 0.6)}
              rx={0.6}
              className={valor ? "cheia" : "vazia"}
            >
              <title>{`${diaCurto(ponto.dia)}: ${valor}`}</title>
            </rect>
          );
        })}
      </svg>
      <div className="dash-eixo" aria-hidden="true">
        <span>{pontos.length ? diaCurto(pontos[0].dia) : ""}</span>
        <span>{pontos.length ? diaCurto(pontos[pontos.length - 1].dia) : ""}</span>
      </div>
    </figure>
  );
}

/** O funil em barras: cada etapa mostra o total e quanto passou da etapa anterior. */
export function Funil({ etapas }: { etapas: { etapa: string; total: number }[] }) {
  const topo = Math.max(1, etapas[0]?.total ?? 0, ...etapas.map((etapa) => etapa.total));
  return (
    <ol className="dash-funil">
      {etapas.map((etapa, indice) => {
        const anterior = indice > 0 ? etapas[indice - 1].total : 0;
        const passou = indice > 0 && anterior > 0 ? Math.round((etapa.total / anterior) * 100) : null;
        return (
          <li key={etapa.etapa}>
            <div className="dash-funil-texto">
              <span>{etapa.etapa}</span>
              <strong>{etapa.total.toLocaleString("pt-BR")}</strong>
              {passou === null ? null : <small>{passou}% da etapa anterior</small>}
            </div>
            <div className="dash-funil-trilho" aria-hidden="true">
              <span style={{ width: `${Math.max((etapa.total / topo) * 100, etapa.total ? 2 : 0)}%` }} />
            </div>
          </li>
        );
      })}
    </ol>
  );
}

/** Uma lista de nomes com a barra proporcional ao maior. */
export function Barras({ itens, vazio }: { itens: Record<string, number>; vazio: string }) {
  const pares = Object.entries(itens).sort((a, b) => b[1] - a[1]);
  if (!pares.length) {
    return <p className="dash-vazio">{vazio}</p>;
  }
  const maior = Math.max(1, ...pares.map(([, valor]) => valor));
  return (
    <ul className="dash-barras">
      {pares.map(([nome, valor]) => (
        <li key={nome}>
          <span>{nome}</span>
          <span className="dash-funil-trilho" aria-hidden="true">
            <span style={{ width: `${(valor / maior) * 100}%` }} />
          </span>
          <strong>{valor.toLocaleString("pt-BR")}</strong>
        </li>
      ))}
    </ul>
  );
}
