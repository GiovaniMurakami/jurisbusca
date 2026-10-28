import { motion, type HTMLMotionProps, type Variants } from "motion/react";

const SUAVE = [0.22, 1, 0.36, 1] as const;

/** Um bloco que sobe e aparece quando entra na tela, uma vez só. */
export function Revelar({ atraso = 0, ...props }: HTMLMotionProps<"div"> & { atraso?: number }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 24 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-80px" }}
      transition={{ duration: 0.6, ease: SUAVE, delay: atraso }}
      {...props}
    />
  );
}

/** A lista entra em sequência: cada item espera o anterior. */
export const grupo: Variants = {
  oculto: {},
  visivel: { transition: { staggerChildren: 0.07, delayChildren: 0.05 } },
};

export const item: Variants = {
  oculto: { opacity: 0, y: 16 },
  visivel: { opacity: 1, y: 0, transition: { duration: 0.5, ease: SUAVE } },
};

export const naTela = { initial: "oculto", whileInView: "visivel", viewport: { once: true, margin: "-60px" } } as const;
