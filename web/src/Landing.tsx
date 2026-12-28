import { motion } from "motion/react";
import { useEffect } from "react";
import { BlurReveal } from "@/components/blur-reveal";
import { Wordmark } from "./brand";
import { Rodape } from "./Documentos";
import { Icon } from "./icons";
import { BuscaGratis } from "./landing/BuscaGratis";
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
    <Esqueleto className="esqueleto-botao esqueleto-cta" />
  ) : (
    <button type="button" className="cta-principal" onClick={dentro ? onEntrar : onCriar}>
      <span>{dentro ? "Abrir conversas" : "Pesquisar grátis"}</span>
      <span className="cta-seta" aria-hidden="true">
        <Icon nome="seta" />
      </span>
    </button>
  );

  return (
    <div className="inicio">
      <header className="topo">
        <div className="topo-miolo">
          <Wordmark />
          <nav className="topo-links" aria-label="Seções da página">
            <a href="#recursos">Recursos</a>
            <a href="#planos" onClick={() => medir("planos")}>Planos</a>
            <a href="#perguntas">Perguntas</a>
          </nav>
          <div className="topo-acoes">
            <BotaoTema />
            {!carregandoConta && !dentro ? (
              <button type="button" className="texto topo-entrar" onClick={onEntrar}>
                Entrar
              </button>
            ) : null}
            {carregandoConta ? (
              <Esqueleto className="esqueleto-botao" />
            ) : (
              <button type="button" className="topo-criar" onClick={dentro ? onEntrar : onCriar}>
                {dentro ? "Abrir conversas" : "Criar conta"}
              </button>
            )}
          </div>
        </div>
      </header>

      <main>
        <section className="hero">
          <motion.div initial="oculto" animate="visivel" transition={{ staggerChildren: 0.12, delayChildren: 0.1 }}>
            <BlurReveal as="h1" speedReveal={2} speedSegment={0.6}>
              Da pergunta à citação, em segundos.
            </BlurReveal>
            <motion.p className="lead" variants={item}>
              Jurisprudência do TJSP, outros TJs e 24 TRTs, com a ementa oficial inteira e o link do acórdão.
            </motion.p>
            {carregandoConta ? (
              <motion.div className="chamadas hero-cta" variants={item}>
                {principal}
              </motion.div>
            ) : dentro ? (
              <motion.div className="chamadas hero-cta" variants={item}>
                {principal}
              </motion.div>
            ) : (
              <motion.div className="hero-busca" variants={item}>
                <BuscaGratis
                  onCriar={onCriar}
                  onAssinar={() => {
                    medir("planos");
                    document.getElementById("planos")?.scrollIntoView({ behavior: "smooth" });
                  }}
                />
                <ul className="garantias">
                  <li>
                    <Icon nome="check" />
                    10 buscas grátis por dia, sem conta
                  </li>
                  <li>
                    <Icon nome="check" />
                    Depois, 10 por mês sem cartão
                  </li>
                  <li>
                    <Icon nome="check" />
                    1º mês com 90% OFF
                  </li>
                </ul>
              </motion.div>
            )}
          </motion.div>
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
