import { Wordmark } from "./brand";
import { Rodape } from "./Documentos";
import { Icon } from "./icons";
import { Demonstracao } from "./landing/Demonstracao";
import { Cobertura, Passos, Perguntas, Recursos } from "./landing/Secoes";
import { ListaDePlanos, useAssinar, usePlanos } from "./Planos";
import { Esqueleto } from "./Skeleton";
import { BotaoTema } from "./modo";

export function Landing({
  dentro,
  carregandoConta,
  onEntrar,
  onCriar,
  onAbrir,
}: {
  dentro: boolean;
  carregandoConta: boolean;
  onEntrar: () => void;
  onCriar: () => void;
  onAbrir: (path: string) => void;
}) {
  const { planos, prontos } = usePlanos();
  const { assinando, aviso, assinar } = useAssinar();

  function escolher(plano: string, usuarios: number) {
    if (!dentro) {
      onCriar();
      return;
    }
    assinar(plano, usuarios);
  }

  const principal = carregandoConta ? (
    <Esqueleto className="esqueleto-botao" />
  ) : (
    <button type="button" className="acao" onClick={dentro ? onEntrar : onCriar}>
      {dentro ? "Abrir conversas" : "Começar grátis"}
      <Icon nome="seta" />
    </button>
  );

  return (
    <div className="inicio">
      <header className="topo">
        <div className="topo-miolo">
          <Wordmark />
          <nav aria-label="Página inicial">
            <div className="topo-links">
              <a href="#como">Como funciona</a>
              <a href="#recursos">Recursos</a>
              <a href="#planos">Planos</a>
            </div>
            {!carregandoConta && !dentro ? (
              <button type="button" className="texto topo-entrar" onClick={onEntrar}>
                Entrar
              </button>
            ) : null}
            {carregandoConta ? (
              <Esqueleto className="esqueleto-botao" />
            ) : (
              <button type="button" className="acao topo-cta" onClick={dentro ? onEntrar : onCriar}>
                {dentro ? "Abrir conversas" : <>Começar<span className="longo"> grátis</span></>}
                <Icon nome="seta" />
              </button>
            )}
            <BotaoTema />
          </nav>
        </div>
      </header>

      <main>
        <section className="hero">
          <div>
            <p className="olho">Jurisprudência de segundo grau</p>
            <h1>Peça o tema. A resposta cita a decisão.</h1>
            <p className="lead">
              O JurisBusca consulta o TJSP, outros tribunais de justiça e os 24 TRTs e devolve o processo, o relator, a ementa oficial
              inteira e o link do acórdão. A conversa continua no recorte que você pedir.
            </p>
            <div className="chamadas">
              {principal}
              <a className="secundario" href="#planos">
                Ver planos
              </a>
            </div>
            <ul className="garantias">
              <li>10 mensagens por mês sem custo</li>
              <li>Sem cartão para começar</li>
              <li>Ementa oficial, sem resumo do modelo</li>
            </ul>
          </div>
          <Demonstracao />
        </section>

        <Cobertura />
        <Passos />
        <Recursos />

        <section id="planos" className="faixa">
          <p className="olho">Planos</p>
          <h2>Comece grátis. Assine quando precisar de mais.</h2>
          <ListaDePlanos
            planos={planos}
            prontos={prontos}
            assinando={assinando}
            aviso={aviso}
            onAssinar={escolher}
            onGratis={dentro ? onEntrar : onCriar}
          />
        </section>

        <Perguntas />

        <section className="faixa">
          <div className="fechamento">
            <h2>Comece pela próxima pesquisa.</h2>
            <p>10 mensagens por mês sem custo e sem cartão. A leitura é do que o tribunal publicou; não é parecer.</p>
            <div className="chamadas">
              {principal}
              {!carregandoConta && !dentro ? (
                <button type="button" className="secundario" onClick={onEntrar}>
                  Já tenho conta
                </button>
              ) : null}
            </div>
          </div>
        </section>
      </main>

      <Rodape onAbrir={onAbrir} />
    </div>
  );
}
