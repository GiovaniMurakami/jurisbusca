import { Icon } from "../icons";

const CORTES = ["TJSP", "TJAC", "TJAL", "TJAM", "TJMS", "TJBA", "TJDFT", "TJES", "TJPA", "TJSC"];

/** As cortes com leitura da consulta pública. */
export function Cobertura() {
  return (
    <section className="cobertura" aria-labelledby="cobertura-titulo">
      <p id="cobertura-titulo">Consulta pública de</p>
      <ul>
        {CORTES.map((corte) => (
          <li key={corte}>{corte}</li>
        ))}
        <li>TRT da 1ª à 24ª Região</li>
      </ul>
    </section>
  );
}

const PASSOS = [
  { titulo: "Descreva o caso", texto: "Escreva o tema e o período, dite a pergunta ou anexe a petição." },
  { titulo: "Receba os julgados", texto: "Processo, classe, órgão, data, relator, a ementa oficial inteira e o link do acórdão." },
  { titulo: "Refine na conversa", texto: "Peça outro período, uma classe ou uma expressão. A busca mantém o tema." },
];

export function Passos() {
  return (
    <section id="como" className="faixa">
      <p className="olho">Como funciona</p>
      <h2>Três passos, sem formulário de busca.</h2>
      <ol className="passos-numerados">
        {PASSOS.map((passo, indice) => (
          <li key={passo.titulo}>
            <span aria-hidden="true">{indice + 1}</span>
            <strong>{passo.titulo}</strong>
            <p>{passo.texto}</p>
          </li>
        ))}
      </ol>
    </section>
  );
}

const RECURSOS = [
  {
    icone: "documento",
    titulo: "Ementa oficial inteira",
    texto: "A resposta traz o texto que o tribunal publicou. O modelo não resume nem reescreve a ementa.",
  },
  {
    icone: "check",
    titulo: "Citação conferida",
    texto: "O selo confere o número CNJ, o tribunal e o endereço do link. Copiar citação leva tudo pronto.",
  },
  {
    icone: "busca",
    titulo: "Recorte na conversa",
    texto: "Período, classe e expressão entram como filtro. Os embargos do mesmo processo vêm na mensagem seguinte.",
  },
  {
    icone: "baixar",
    titulo: "Exportação",
    texto: "A conversa sai em Markdown ou para o Word, com o link de cada acórdão.",
  },
  {
    icone: "clipe",
    titulo: "Petição anexada",
    texto: "A busca cruza o texto da petição com os julgados. O texto segue uma vez e não fica gravado.",
    plano: "Profissional e Escritório",
  },
  {
    icone: "mensagem",
    titulo: "Sua IA conectada",
    texto: "Claude, ChatGPT, Cursor e VS Code consultam pelo login da sua conta, com um cartão por decisão.",
    plano: "Profissional e Escritório",
  },
];

export function Recursos() {
  return (
    <section id="recursos" className="faixa">
      <p className="olho">Recursos</p>
      <h2>O que vem em cada resposta.</h2>
      <ul className="recursos">
        {RECURSOS.map((recurso) => (
          <li key={recurso.titulo}>
            <Icon nome={recurso.icone} />
            <strong>{recurso.titulo}</strong>
            <p>{recurso.texto}</p>
            {recurso.plano ? <small>{recurso.plano}</small> : null}
          </li>
        ))}
      </ul>
    </section>
  );
}

const PERGUNTAS = [
  {
    pergunta: "O JurisBusca dá parecer?",
    resposta:
      "Não. Ele pesquisa o que o tribunal publicou e cita a decisão. Não estima chance de êxito e não diz como um caso deve ser julgado.",
  },
  {
    pergunta: "De onde vêm as decisões?",
    resposta:
      "Da consulta pública de jurisprudência de cada tribunal: o e-SAJ no TJSP, no TJAC, no TJAL, no TJAM e no TJMS, a página da própria corte no TJBA, no TJDFT, no TJES, no TJPA e no TJSC, e a consulta nacional da Justiça do Trabalho nos TRTs. Cada decisão leva o link do acórdão.",
  },
  {
    pergunta: "Preciso de cartão para começar?",
    resposta: "Não. A conta nova tem 10 mensagens por mês no plano Grátis. O cartão só entra quando você assina um plano.",
  },
  {
    pergunta: "O que conta como mensagem?",
    resposta: "Cada envio concluído na conversa conta uma mensagem. O painel do plano mostra o consumo do período e o ritmo até a renovação.",
  },
  {
    pergunta: "Posso cancelar?",
    resposta: "Sim. Cancelar a renovação mantém o plano até o fim do período pago. Depois disso, a conta volta ao Grátis.",
  },
  {
    pergunta: "Como funciona no escritório?",
    resposta:
      "O titular assina por usuário, convida a equipe por e-mail e acompanha quantas mensagens cada pessoa enviou. O titular não lê as conversas dos membros.",
  },
];

export function Perguntas() {
  return (
    <section id="perguntas" className="faixa">
      <p className="olho">Perguntas</p>
      <h2>Antes de começar.</h2>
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
