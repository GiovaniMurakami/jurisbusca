import { BlurReveal } from "@/components/blur-reveal";
import { RichButton } from "@/components/rich-button";
import { Wordmark } from "./brand";
import { Rodape } from "./Documentos";
import { Icon } from "./icons";
import { Demonstracao } from "./landing/Demonstracao";
import { Cobertura, Perguntas, Recursos } from "./landing/Secoes";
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
    <RichButton color="blue" size="lg" className="rounded-full px-5" onClick={dentro ? onEntrar : onCriar}>
      {dentro ? "Abrir conversas" : "Começar grátis"}
      <Icon nome="seta" />
    </RichButton>
  );

  return (
    <div className="inicio">
      <header className="topo">
        <div className="topo-miolo">
          <Wordmark />
          <nav aria-label="Página inicial">
            <div className="topo-links">
              <a href="#recursos">Recursos</a>
              <a href="#planos">Planos</a>
              <a href="#perguntas">Perguntas</a>
            </div>
            {!carregandoConta && !dentro ? (
              <button type="button" className="texto topo-entrar" onClick={onEntrar}>
                Entrar
              </button>
            ) : null}
            {carregandoConta ? (
              <Esqueleto className="esqueleto-botao" />
            ) : (
              <RichButton color="blue" className="topo-cta rounded-full px-4" onClick={dentro ? onEntrar : onCriar}>
                {dentro ? "Abrir conversas" : <>Começar<span className="longo"> grátis</span></>}
                <Icon nome="seta" />
              </RichButton>
            )}
            <BotaoTema />
          </nav>
        </div>
      </header>

      <main>
        <section className="hero">
          <div>
            <p className="olho">Jurisprudência de segundo grau</p>
            <BlurReveal as="h1" speedReveal={2} speedSegment={0.6}>
              Peça o tema. A resposta cita a decisão.
            </BlurReveal>
            <p className="lead">Acórdãos do TJSP, de outros tribunais de justiça e dos TRTs, com a ementa oficial e o link.</p>
            <div className="chamadas">
              {principal}
              <a className="secundario" href="#planos">
                Ver planos
              </a>
            </div>
            {dentro ? null : <p className="garantias">Grátis para começar · sem cartão</p>}
          </div>
          <Demonstracao />
        </section>

        <Cobertura />
        <Recursos />

        <section id="planos" className="faixa">
          <h2>Comece grátis.</h2>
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
            <p>Pesquisa do que o tribunal publicou. Não é parecer.</p>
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
