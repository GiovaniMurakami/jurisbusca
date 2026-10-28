import { AnimatePresence, motion } from "motion/react";
import { useId, useState } from "react";
import { grupo, item, naTela } from "./Animado";

const PERGUNTAS = [
  {
    pergunta: "É parecer jurídico?",
    resposta: "Não. O JurisBusca cita o que o tribunal publicou. Não estima chance de êxito.",
  },
  {
    pergunta: "De onde vêm as decisões?",
    resposta: "Da consulta pública de cada tribunal. Toda decisão leva o link do acórdão.",
  },
  {
    pergunta: "Preciso de cartão?",
    resposta: "Não. O Grátis tem 10 mensagens por mês. O cartão só entra ao assinar.",
  },
  {
    pergunta: "Posso cancelar?",
    resposta: "Sim. O plano segue até o fim do período pago e a conta volta ao Grátis.",
  },
];

/** As perguntas em acordeão: uma aberta por vez, a resposta desliza e o + gira até virar ×. */
export function Perguntas() {
  const base = useId();
  const [aberta, setAberta] = useState<number | null>(null);
  return (
    <section id="perguntas" className="faixa">
      <h2>Perguntas.</h2>
      <motion.div className="perguntas" variants={grupo} {...naTela}>
        {PERGUNTAS.map((pergunta, indice) => {
          const ativa = aberta === indice;
          const rotulo = `${base}-pergunta-${indice}`;
          const painel = `${base}-resposta-${indice}`;
          return (
            <motion.div className="pergunta" data-aberta={ativa || undefined} key={pergunta.pergunta} variants={item}>
              <h3>
                <button
                  type="button"
                  className="pergunta-botao"
                  aria-expanded={ativa}
                  aria-controls={painel}
                  onClick={() => setAberta(ativa ? null : indice)}
                >
                  <span id={rotulo}>{pergunta.pergunta}</span>
                  <motion.span
                    className="pergunta-sinal"
                    aria-hidden="true"
                    animate={{ rotate: ativa ? 45 : 0 }}
                    transition={{ type: "spring", stiffness: 300, damping: 20 }}
                  >
                    +
                  </motion.span>
                </button>
              </h3>
              <AnimatePresence initial={false}>
                {ativa ? (
                  <motion.div
                    key="resposta"
                    id={painel}
                    role="region"
                    aria-labelledby={rotulo}
                    className="pergunta-resposta"
                    initial={{ height: 0, opacity: 0 }}
                    animate={{ height: "auto", opacity: 1 }}
                    exit={{ height: 0, opacity: 0 }}
                    transition={{ height: { duration: 0.32, ease: [0.22, 1, 0.36, 1] }, opacity: { duration: 0.2 } }}
                  >
                    <motion.p initial={{ y: -6 }} animate={{ y: 0 }} exit={{ y: -6 }} transition={{ duration: 0.28 }}>
                      {pergunta.resposta}
                    </motion.p>
                  </motion.div>
                ) : null}
              </AnimatePresence>
            </motion.div>
          );
        })}
      </motion.div>
    </section>
  );
}
