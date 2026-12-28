import { useEffect, useId, useState } from "react";
import { ApiError, api } from "../api";
import { PLANOS_PADRAO } from "../billing";
import { citacao } from "../citacao";
import { Icon } from "../icons";
import { Badge } from "@/components/badge";

const EXEMPLOS = [
  { rotulo: "TJSP — Dano moral atraso de voo", pergunta: "TJSP — Dano moral atraso de voo", tribunal: "TJSP" },
  { rotulo: "TRT-2 — Horas extras cargo de confiança", pergunta: "TRT-2 — Horas extras cargo de confiança", tribunal: "TRT2" },
  { rotulo: "TJSP — Negativação indevida", pergunta: "TJSP — Negativação indevida", tribunal: "TJSP" },
] as const;

const SESSAO_CHAVE = "jurisbusca-busca-anonima";

type DecisaoAnonima = {
  processo: string;
  classe: string;
  relator: string;
  orgao: string;
  data: string;
  ementa: string;
  link: string;
};

type Resultado = {
  consumiu: boolean;
  precisaRefinar?: boolean;
  tribunal: string;
  texto: string;
  decisoes: DecisaoAnonima[];
  total: number;
};

function sessaoAnonima() {
  try {
    const atual = sessionStorage.getItem(SESSAO_CHAVE);
    if (atual) return atual;
    const nova = crypto.randomUUID();
    sessionStorage.setItem(SESSAO_CHAVE, nova);
    return nova;
  } catch {
    return crypto.randomUUID();
  }
}

function precoPrimeiroMes(centavos: number) {
  return (Math.max(centavos * 0.1, 0) / 100).toLocaleString("pt-BR", {
    style: "currency",
    currency: "BRL",
    minimumFractionDigits: centavos % 1000 ? 2 : 0,
  });
}

function precoCheio(centavos: number) {
  return (centavos / 100).toLocaleString("pt-BR", {
    style: "currency",
    currency: "BRL",
    minimumFractionDigits: centavos % 100 ? 2 : 0,
  });
}

export function BuscaGratis({
  onCriar,
  onAssinar,
}: {
  onCriar: () => void;
  onAssinar: () => void;
}) {
  const id = useId();
  const [pergunta, setPergunta] = useState("");
  const [carregando, setCarregando] = useState(false);
  const [resultado, setResultado] = useState<Resultado | null>(null);
  const [bloqueado, setBloqueado] = useState(false);
  const [erro, setErro] = useState("");
  const entrada = PLANOS_PADRAO.find((plano) => plano.id === "entrada") ?? PLANOS_PADRAO[1];

  useEffect(() => {
    if (sessionStorage.getItem(`${SESSAO_CHAVE}:esgotada`) === "1") {
      setBloqueado(true);
    }
  }, []);

  async function pesquisar(texto: string, tribunal = "") {
    const tema = texto.trim();
    if (!tema || carregando) return;
    setCarregando(true);
    setErro("");
    setBloqueado(false);
    try {
      const payload = await api<Resultado>("/busca-anonima", {
        method: "POST",
        body: JSON.stringify({ pergunta: tema, tribunal, sessao: sessaoAnonima() }),
      });
      setResultado(payload);
      setPergunta(tema);
      if (payload.consumiu) {
        sessionStorage.setItem(`${SESSAO_CHAVE}:esgotada`, "1");
      }
    } catch (falha) {
      if (falha instanceof ApiError && falha.status === 402) {
        setBloqueado(true);
        setResultado(null);
        sessionStorage.setItem(`${SESSAO_CHAVE}:esgotada`, "1");
        return;
      }
      setErro(falha instanceof Error ? falha.message : "Não foi possível pesquisar.");
    } finally {
      setCarregando(false);
    }
  }

  return (
    <div className="busca-gratis">
      <form
        className="busca-gratis-barra"
        onSubmit={(event) => {
          event.preventDefault();
          void pesquisar(pergunta);
        }}
      >
        <label className="sr" htmlFor={id}>
          Pesquisar jurisprudência sem criar conta
        </label>
        <input
          id={id}
          value={pergunta}
          onChange={(event) => setPergunta(event.target.value)}
          placeholder="Pesquise jurisprudência sem criar conta"
          disabled={carregando}
          autoComplete="off"
        />
        <button type="submit" className="cta-principal" disabled={carregando || !pergunta.trim()}>
          <span>{carregando ? "Consultando…" : "Pesquisar"}</span>
        </button>
      </form>
      <ul className="busca-gratis-exemplos" aria-label="Exemplos de pesquisa">
        {EXEMPLOS.map((exemplo) => (
          <li key={exemplo.rotulo}>
            <button type="button" disabled={carregando} onClick={() => void pesquisar(exemplo.pergunta, exemplo.tribunal)}>
              {exemplo.rotulo}
            </button>
          </li>
        ))}
      </ul>
      {erro ? (
        <p className="erro" role="alert">
          {erro}
        </p>
      ) : null}
      {bloqueado ? <ConviteConta onCriar={onCriar} onAssinar={onAssinar} entrada={entrada} /> : null}
      {resultado && !bloqueado ? (
        <ResultadoAnonimo resultado={resultado} onCriar={onCriar} onAssinar={onAssinar} entrada={entrada} />
      ) : null}
    </div>
  );
}

function ResultadoAnonimo({
  resultado,
  onCriar,
  onAssinar,
  entrada,
}: {
  resultado: Resultado;
  onCriar: () => void;
  onAssinar: () => void;
  entrada: (typeof PLANOS_PADRAO)[number];
}) {
  return (
    <div className="busca-gratis-resultado">
      <p className="busca-gratis-resumo">
        {resultado.tribunal}
        {resultado.total > 0 ? ` · ${resultado.total.toLocaleString("pt-BR")} julgados` : null}
      </p>
      {resultado.decisoes.length ? (
        resultado.decisoes.map((decisao) => (
          <CartaoOficial key={`${decisao.processo}-${decisao.link}`} decisao={decisao} tribunal={resultado.tribunal} />
        ))
      ) : (
        <p className="busca-gratis-texto">{resultado.texto}</p>
      )}
      {resultado.consumiu ? <ConviteConta onCriar={onCriar} onAssinar={onAssinar} entrada={entrada} destaque /> : null}
      {!resultado.consumiu ? <p className="busca-gratis-aviso">{resultado.texto.includes("não consumiu") ? "Esta interação não consumiu sua busca." : null}</p> : null}
    </div>
  );
}

function CartaoOficial({ decisao, tribunal }: { decisao: DecisaoAnonima; tribunal: string }) {
  const [copiada, setCopiada] = useState(false);
  const dados = [decisao.classe, decisao.orgao, decisao.relator, decisao.data].filter(Boolean).join(" · ");

  function copiar() {
    navigator.clipboard
      ?.writeText(citacao(decisao, tribunal))
      .then(() => {
        setCopiada(true);
        window.setTimeout(() => setCopiada(false), 1800);
      })
      .catch(() => undefined);
  }

  return (
    <article className="busca-gratis-decisao">
      <p className="demo-processo">
        <strong>{decisao.processo || "Decisão"}</strong>
        <Badge variant="green" className="conferencia gap-1">
          <Icon nome="check" />
          Oficial
        </Badge>
      </p>
      {dados ? <p className="demo-dados">{dados}</p> : null}
      <p className="demo-ementa">{decisao.ementa}</p>
      <div className="demo-acoes">
        {decisao.link ? (
          <a href={decisao.link} target="_blank" rel="noreferrer">
            Abrir acórdão
            <Icon nome="externo" />
          </a>
        ) : null}
        <button type="button" onClick={copiar} aria-live="polite">
          <Icon nome={copiada ? "check" : "copiar"} />
          {copiada ? "Citação copiada" : "Copiar citação"}
        </button>
      </div>
    </article>
  );
}

function ConviteConta({
  onCriar,
  onAssinar,
  entrada,
  destaque = false,
}: {
  onCriar: () => void;
  onAssinar: () => void;
  entrada: (typeof PLANOS_PADRAO)[number];
  destaque?: boolean;
}) {
  return (
    <aside className={destaque ? "busca-gratis-cta" : "busca-gratis-modal"} role="dialog" aria-label="Continuar no JurisBusca">
      <h3>{destaque ? "Gostou do resultado?" : "Busca gratuita usada"}</h3>
      <p>
        Crie uma conta grátis — 10 mensagens por mês, sem cartão — ou assine o 1º mês com 90% OFF
        ({precoPrimeiroMes(entrada.centavos)} no Entrada; depois {precoCheio(entrada.centavos)}/mês).
      </p>
      <div className="chamadas">
        <button type="button" className="cta-principal" onClick={onCriar}>
          <span>Criar conta grátis</span>
        </button>
        <button type="button" className="secundario" onClick={onAssinar}>
          1º mês com 90% OFF
        </button>
      </div>
    </aside>
  );
}
