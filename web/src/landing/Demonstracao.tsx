import { motion, useInView, useReducedMotion } from "motion/react";
import { useEffect, useRef, useState } from "react";
import { Badge } from "@/components/badge";
import { ShimmerText } from "@/components/shimmer-text";
import { Retrato } from "../brand";
import { citacao } from "../citacao";
import { Icon } from "../icons";

const ACORDAO = "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=21180153&cdForo=0&casChecked=true";
const EMENTA =
  "Transporte aéreo. Ação indenizatória. Contexto dos autos que revela a falha na prestação dos serviços pela ré. Atraso no voo que acarretou a chegada ao destino final com atraso de mais de 12 horas. Danos morais caracterizados. Indenização devida. Sentença mantida. RECURSO NÃO PROVIDO.";
const CITACAO = citacao(
  {
    processo: "1016147-06.2025.8.26.0068",
    classe: "Apelação Cível",
    relator: "Luis Carlos de Barros",
    orgao: "20ª Câmara de Direito Privado",
    data: "17/11/2026",
    ementa: EMENTA,
    link: ACORDAO,
  },
  "TJSP",
);
const ESPERA_MS = 1400;
const SUAVE = [0.22, 1, 0.36, 1] as const;

/** Uma consulta real, desenhada como a aplicação: a pergunta, a espera curta e a decisão citada. */
export function Demonstracao() {
  const quadro = useRef<HTMLElement>(null);
  const naTela = useInView(quadro, { once: true, amount: 0.4 });
  const reduzir = useReducedMotion();
  const [pronta, setPronta] = useState(false);
  const [aberta, setAberta] = useState(false);
  const [copiada, setCopiada] = useState(false);
  const mostrar = pronta || reduzir;

  useEffect(() => {
    if (reduzir || !naTela) return;
    const espera = window.setTimeout(() => setPronta(true), ESPERA_MS);
    return () => window.clearTimeout(espera);
  }, [reduzir, naTela]);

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
    <figure ref={quadro} className="demo" aria-label="Exemplo de consulta no JurisBusca">
      <div className="demo-barra" aria-hidden="true">
        <span />
        <span />
        <span />
        <small>jurisbusca.com.br/app</small>
      </div>
      <div className="demo-corpo">
        <p className="eu">Atraso de voo e dano moral em 2026.</p>
        <div className="fala">
          <Retrato nome />
          <div className="demo-resposta">
            {mostrar ? null : (
              <ShimmerText className="demo-espera" duration={1.2} delay={0}>
                Consultando o TJSP…
              </ShimmerText>
            )}
            <motion.div
              className="ficha"
              aria-hidden={!mostrar}
              initial={false}
              animate={mostrar ? { opacity: 1, y: 0, filter: "blur(0px)" } : { opacity: 0, y: 8, filter: "blur(6px)" }}
              transition={{ duration: 0.5, ease: SUAVE }}
            >
              <p className="demo-consulta">TJSP · 115 julgados</p>
              <p className="demo-processo">
                <strong>1016147-06.2025.8.26.0068</strong>
                <Badge variant="green" className="conferencia gap-1">
                  <Icon nome="check" />
                  Conferida
                </Badge>
              </p>
              <p className="demo-dados">Apelação Cível · 20ª Câmara de Direito Privado · 17/11/2026</p>
              <p className={aberta ? "demo-ementa" : "demo-ementa demo-ementa-curta"}>{EMENTA}</p>
              <div className="demo-acoes">
                <a href={ACORDAO} target="_blank" rel="noreferrer" tabIndex={mostrar ? undefined : -1}>
                  Abrir acórdão
                  <Icon nome="externo" />
                </a>
                <button type="button" onClick={copiar} aria-live="polite" tabIndex={mostrar ? undefined : -1}>
                  <Icon nome={copiada ? "check" : "copiar"} />
                  {copiada ? "Citação copiada" : "Copiar citação"}
                </button>
                <button
                  type="button"
                  className="demo-expandir"
                  aria-expanded={aberta}
                  onClick={() => setAberta((atual) => !atual)}
                  tabIndex={mostrar ? undefined : -1}
                >
                  {aberta ? "Recolher" : "Ver ementa"}
                </button>
              </div>
            </motion.div>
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
