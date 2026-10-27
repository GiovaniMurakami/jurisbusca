import { Badge } from "@/components/badge";
import { Marquee } from "@/components/marquee";
import { Icon } from "../icons";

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
      <ul className="recursos">
        {RECURSOS.map((recurso) => (
          <li key={recurso.titulo}>
            <Icon nome={recurso.icone} />
            <strong>{recurso.titulo}</strong>
            {recurso.plano ? <Badge variant="blue" className="ml-auto">Profissional</Badge> : null}
          </li>
        ))}
      </ul>
    </section>
  );
}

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

export function Perguntas() {
  return (
    <section id="perguntas" className="faixa">
      <h2>Perguntas.</h2>
      <div className="perguntas">
        {PERGUNTAS.map((item) => (
          <details key={item.pergunta} name="perguntas">
            <summary>{item.pergunta}</summary>
            <p>{item.resposta}</p>
          </details>
        ))}
      </div>
    </section>
  );
}
