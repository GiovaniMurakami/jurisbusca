import { Retrato, Wordmark } from "./brand";

export function Esqueleto({
  className = "",
  largura,
}: {
  className?: string;
  largura?: string;
}) {
  return (
    <span
      className={className ? `esqueleto ${className}` : "esqueleto"}
      style={largura ? { width: largura } : undefined}
      aria-hidden="true"
    />
  );
}

export function EsqueletoLista() {
  return (
    <>
      <li className="sr" role="status">Carregando conversas</li>
      {[0, 1, 2, 3].map((indice) => (
        <li className="item esqueleto-item" key={indice} aria-hidden="true">
          <span className="esqueleto esqueleto-icone" />
          <span className="item-texto">
            <Esqueleto className="esqueleto-linha" />
            <Esqueleto className="esqueleto-linha curta" />
          </span>
        </li>
      ))}
    </>
  );
}

export function EsqueletoFio({ rotulo }: { rotulo: string }) {
  return (
    <div className="esqueleto-fio" role="status">
      <span className="sr">{rotulo}</span>
      <Esqueleto className="esqueleto-bolha direita" />
      <Esqueleto className="esqueleto-bolha" />
      <Esqueleto className="esqueleto-bolha curta" />
    </div>
  );
}

export function EsqueletoResposta() {
  return (
    <div className="fala" role="status">
      <Retrato />
      <div className="resposta esqueleto-resposta">
        <span className="sr">Consultando o tribunal</span>
        <Esqueleto className="esqueleto-linha" />
        <Esqueleto className="esqueleto-linha" />
        <Esqueleto className="esqueleto-linha media" />
        <Esqueleto className="esqueleto-linha curta" />
      </div>
    </div>
  );
}

export function EsqueletoEntrada() {
  return (
    <main className="entrada" role="status">
      <span className="sr">Carregando</span>
      <div className="cartao" aria-hidden="true">
        <Wordmark />
        <Esqueleto className="esqueleto-titulo" />
        <Esqueleto className="esqueleto-linha" />
        <Esqueleto className="esqueleto-campo" />
        <Esqueleto className="esqueleto-campo" />
        <Esqueleto className="esqueleto-botao" />
      </div>
    </main>
  );
}

export function EsqueletoAplicacao() {
  return (
    <div className="aplicacao" role="status">
      <span className="sr">Carregando</span>
      <aside aria-hidden="true">
        <div className="lado-topo">
          <Wordmark />
          <Esqueleto className="esqueleto-botao" />
        </div>
        <ul className="lista">
          <EsqueletoLista />
        </ul>
      </aside>
      <section className="conversa">
        <header className="barra">
          <Esqueleto className="esqueleto-titulo" />
        </header>
        <div className="fio">
          <EsqueletoFio rotulo="Carregando a conversa" />
        </div>
      </section>
    </div>
  );
}

export function EsqueletoPlano() {
  return (
    <article className="plano" aria-hidden="true">
      <Esqueleto className="esqueleto-linha curta" />
      <Esqueleto className="esqueleto-preco" />
      <Esqueleto className="esqueleto-linha" />
      <Esqueleto className="esqueleto-linha media" />
      <Esqueleto className="esqueleto-botao" />
    </article>
  );
}

export function EsqueletoPainel() {
  return (
    <div role="status">
      <span className="sr">Carregando o plano</span>
      <Esqueleto className="esqueleto-titulo" />
      <Esqueleto className="esqueleto-linha" />
      <Esqueleto className="esqueleto-linha media" />
    </div>
  );
}
