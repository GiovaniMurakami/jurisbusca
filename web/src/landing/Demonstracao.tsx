import { motion, useInView, useReducedMotion } from "motion/react";
import { useEffect, useRef, useState } from "react";
import { Badge } from "@/components/badge";
import { ShimmerText } from "@/components/shimmer-text";
import { Retrato } from "../brand";
import { citacao } from "../citacao";
import { Icon } from "../icons";

const ACORDAO = "https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=21201569&cdForo=0&casChecked=true";
const EMENTA =
  "AÇÃO DECLARATÓRIA DE INEXIGIBILIDADE DE DÉBITO C.C. INDENIZAÇÃO DE DANO MORAL. MORAIS. Inscrição do nome da autora em órgão de proteção ao crédito. Sentença de parcial procedência que condenou o banco réu ao pagamento de indenização por dano moral arbitrada em R$ 3.000,00. Insurgência das partes. Ré que não demonstrou a existência de relação jurídica entre as partes, limitando-se a apresentar notas fiscais unilaterais. DANO MORAL. Negativação indevida que configura dano moral. Orientação consolidada do STJ. Indenização fixada em R$ 3.000,00 que, no caso concreto, atende os princípios da razoabilidade e proporcionalidade. Juros de mora a partir do evento danoso, nos termos da Súmula 54 do STJ. Recurso da ré desprovido. Recurso da autora parcialmente provido.";
const CITACAO = citacao(
  {
    processo: "1052895-75.2024.8.26.0002",
    classe: "Apelação Cível",
    relator: "Cristina Di Giaimo Caboclo",
    orgao: "11ª Câmara de Direito Privado",
    data: "28/11/2026",
    ementa: EMENTA,
    link: ACORDAO,
  },
  "TJSP",
);
const ESPERA_MS = 1600;
const SUAVE = [0.22, 1, 0.36, 1] as const;

/** Uma consulta real, desenhada como a aplicação: a pergunta, a espera curta e a decisão com a ementa inteira. */
export function Demonstracao() {
  const quadro = useRef<HTMLElement>(null);
  const naTela = useInView(quadro, { once: true, amount: 0.4 });
  const reduzir = useReducedMotion();
  const [pronta, setPronta] = useState(false);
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
        <p className="eu">Negativação indevida e dano moral, de setembro a novembro de 2026.</p>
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
              <p className="demo-consulta">TJSP · negativação indevida dano moral · 01/09 a 30/11/2026</p>
              <p className="demo-total">836 julgados encontrados</p>
              <p className="demo-processo">
                <strong>1052895-75.2024.8.26.0002</strong>
                <Badge variant="green" className="conferencia gap-1">
                  <Icon nome="check" />
                  Conferida
                </Badge>
              </p>
              <p className="demo-dados">Apelação Cível · 11ª Câmara de Direito Privado · Cristina Di Giaimo Caboclo · 28/11/2026</p>
              <p className="demo-ementa">{EMENTA}</p>
              <div className="demo-acoes">
                <a href={ACORDAO} target="_blank" rel="noreferrer" tabIndex={mostrar ? undefined : -1}>
                  Abrir acórdão
                  <Icon nome="externo" />
                </a>
                <button type="button" onClick={copiar} aria-live="polite" tabIndex={mostrar ? undefined : -1}>
                  <Icon nome={copiada ? "check" : "copiar"} />
                  {copiada ? "Citação copiada" : "Copiar citação"}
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
