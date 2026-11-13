import { motion } from "motion/react";
import { useEffect } from "react";
import { BlurReveal } from "@/components/blur-reveal";
import { RichButton } from "@/components/rich-button";
import { Wordmark } from "./brand";
import { Rodape } from "./Documentos";
import { Icon } from "./icons";
import { Demonstracao } from "./landing/Demonstracao";
import { Revelar, item } from "./landing/Animado";
import { Perguntas } from "./landing/Perguntas";
import { Cobertura, Recursos } from "./landing/Secoes";
import { ListaDePlanos, useAssinar, usePlanos } from "./Planos";
import { Esqueleto } from "./Skeleton";
import { BotaoTema } from "./modo";
import { medir } from "./medir";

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

  useEffect(() => medir("visita"), []);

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
              <a href="#planos" onClick={() => medir("planos")}>Planos</a>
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
          <motion.div initial="oculto" animate="visivel" transition={{ staggerChildren: 0.12, delayChildren: 0.1 }}>
            <motion.p className="olho" variants={item}>
              TJSP, outros tribunais e TRTs
            </motion.p>
            <BlurReveal as="h1" speedReveal={2} speedSegment={0.6}>
              Pesquise acórdãos de segundo grau.
            </BlurReveal>
            <motion.p className="lead" variants={item}>
              Escreva o tema. A resposta traz a ementa oficial e o link do acórdão.
            </motion.p>
            <motion.div className="chamadas" variants={item}>
              {principal}
              <a className="secundario" href="#planos" onClick={() => medir("planos")}>
                Ver planos
              </a>
            </motion.div>
            {dentro ? null : (
              <motion.p className="garantias" variants={item}>
                Grátis para começar · sem cartão
              </motion.p>
            )}
          </motion.div>
          <Revelar atraso={0.2}>
            <Demonstracao />
          </Revelar>
        </section>

        <Cobertura />
        <Recursos />

        <section id="planos" className="faixa">
          <Revelar>
            <h2>Comece grátis.</h2>
            <ListaDePlanos
              planos={planos}
              prontos={prontos}
              assinando={assinando}
              aviso={aviso}
              onAssinar={escolher}
              onGratis={dentro ? onEntrar : onCriar}
            />
          </Revelar>
        </section>

        <Perguntas />

        <section className="faixa">
          <Revelar className="fechamento">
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
          </Revelar>
        </section>
      </main>

      <Rodape onAbrir={onAbrir} />
    </div>
  );
}
