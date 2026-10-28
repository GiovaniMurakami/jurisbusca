import { motion } from "motion/react";
import { Badge } from "@/components/badge";
import { Marquee } from "@/components/marquee";
import { Icon } from "../icons";
import { grupo, item, naTela } from "./Animado";

const CORTES = ["TJSP", "TJAC", "TJAL", "TJAM", "TJMS", "TJBA", "TJDFT", "TJES", "TJPA", "TJSC", "TRT 1ª a 24ª"];

/** As cortes com leitura da consulta pública. */
export function Cobertura() {
  return (
    <section className="cobertura" aria-label="Tribunais">
      <ul className="sr-only">
        {CORTES.map((corte) => (
          <li key={corte}>{corte}</li>
        ))}
      </ul>
      <Marquee duration={28} pauseOnHover fadeAmount={12} aria-hidden="true">
        {CORTES.map((corte) => (
          <span key={corte} className="cobertura-sigla">{corte}</span>
        ))}
      </Marquee>
    </section>
  );
}

const RECURSOS = [
  { icone: "documento", titulo: "Ementa oficial inteira" },
  { icone: "check", titulo: "Citação conferida" },
  { icone: "busca", titulo: "Filtro por período e classe" },
  { icone: "baixar", titulo: "Exporta para Word" },
  { icone: "clipe", titulo: "Lê a petição anexada", plano: true },
  { icone: "mensagem", titulo: "No Claude e no ChatGPT", plano: true },
];

export function Recursos() {
  return (
    <section id="recursos" className="faixa">
      <h2>Em cada resposta.</h2>
      <motion.ul className="recursos" variants={grupo} {...naTela}>
        {RECURSOS.map((recurso) => (
          <motion.li key={recurso.titulo} variants={item} whileHover={{ y: -3 }} transition={{ type: "spring", stiffness: 300, damping: 22 }}>
            <Icon nome={recurso.icone} />
            <strong>{recurso.titulo}</strong>
            {recurso.plano ? <Badge variant="blue" className="ml-auto">Profissional</Badge> : null}
          </motion.li>
        ))}
      </motion.ul>
    </section>
  );
}
