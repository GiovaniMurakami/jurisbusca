import { useEffect, useState } from "react";
import { api } from "./api";
import { abrirCheckout, MAXIMO_USUARIOS, PLANOS_PADRAO, type Plano } from "./billing";
import { Icon } from "./icons";
import { Esqueleto, EsqueletoPlano } from "./Skeleton";

const RECURSOS: Record<string, string[]> = {
  entrada: ["TJSP, os outros tribunais de justiça e os TRTs", "Citação conferida, cópia e exportação"],
  profissional: ["Tudo do Entrada", "Conexão com Claude, ChatGPT, Cursor e VS Code", "Anexar petição"],
  escritorio: ["Tudo do Profissional", "Franquia somada da equipe", "Convites por e-mail e painel do titular"],
};

export type AvisoDePlano = { plano: string; texto: string };

/** Abre o checkout do plano; um erro fica no cartão daquele plano. */
export function useAssinar() {
  const [assinando, setAssinando] = useState("");
  const [aviso, setAviso] = useState<AvisoDePlano>({ plano: "", texto: "" });
  function assinar(plano: string, usuarios: number) {
    setAviso({ plano: "", texto: "" });
    setAssinando(plano);
    abrirCheckout(plano, usuarios)
      .catch((error) => setAviso({ plano, texto: error instanceof Error ? error.message : "Não foi possível abrir o pagamento." }))
      .finally(() => setAssinando(""));
  }
  return { assinando, aviso, assinar };
}

/** O catálogo à venda. Sem a API, usa o catálogo publicado na página. */
export function usePlanos() {
  const [planos, setPlanos] = useState<Plano[]>([]);
  const [prontos, setProntos] = useState(false);
  useEffect(() => {
    api<{ planos: Plano[] }>("/planos")
      .then((payload) => setPlanos(payload.planos.length ? payload.planos : PLANOS_PADRAO))
      .catch(() => setPlanos(PLANOS_PADRAO))
      .finally(() => setProntos(true));
  }, []);
  return { planos, prontos };
}

export function ListaDePlanos({
  planos,
  prontos,
  assinando,
  aviso,
  compacta = false,
  onAssinar,
  onGratis,
}: {
  planos: Plano[];
  prontos: boolean;
  assinando: string;
  aviso: AvisoDePlano;
  compacta?: boolean;
  onAssinar: (plano: string, usuarios: number) => void;
  onGratis?: () => void;
}) {
  const gratis = compacta ? undefined : planos.find((plano) => plano.gratuito);
  return (
    <div className={compacta ? "planos-lista compacta" : "planos-lista"}>
      {prontos ? null : <EsqueletoPlano />}
      {gratis && onGratis ? <FaixaGratis plano={gratis} onGratis={onGratis} /> : null}
      {planos.filter((plano) => !plano.gratuito).map((plano) => (
        <CartaoDePlano
          key={plano.id}
          plano={plano}
          assinando={assinando === plano.id}
          aviso={aviso.plano === plano.id ? aviso.texto : ""}
          onAssinar={onAssinar}
        />
      ))}
    </div>
  );
}

/** O grátis não tem cartão nem checkout: uma faixa leva ao cadastro. */
function FaixaGratis({ plano, onGratis }: { plano: Plano; onGratis: () => void }) {
  return (
    <article className="plano-gratis">
      <div>
        <p className="olho">{plano.nome}</p>
        <p>
          <strong>{plano.mensagens} mensagens por mês</strong>, sem cartão. {RECURSOS.entrada[0]}, com a citação conferida.
        </p>
      </div>
      <button type="button" className="acao" onClick={onGratis}>
        Começar grátis
        <Icon nome="seta" />
      </button>
    </article>
  );
}

function CartaoDePlano({
  plano,
  assinando,
  aviso,
  onAssinar,
}: {
  plano: Plano;
  assinando: boolean;
  aviso: string;
  onAssinar: (plano: string, usuarios: number) => void;
}) {
  const minimo = plano.minimo_usuarios ?? 1;
  const [usuarios, setUsuarios] = useState(minimo);
  const total = (plano.centavos * usuarios) / 100;
  const mensagens = plano.ilimitado
    ? "Mensagens ilimitadas"
    : plano.por_usuario
      ? `${plano.mensagens} mensagens por usuário, por mês`
      : `${plano.mensagens} mensagens por mês`;

  function mudar(valor: number) {
    setUsuarios(Math.min(MAXIMO_USUARIOS, Math.max(minimo, Number.isFinite(valor) ? Math.round(valor) : minimo)));
  }

  return (
    <article className="plano">
      <p className="olho">{plano.nome}</p>
      <p className="preco">
        {plano.preco}
        <span>{plano.por_usuario ? "/usuário" : `/${plano.intervalo}`}</span>
      </p>
      {plano.por_usuario ? <p className="plano-nota">por mês, a partir de {minimo} usuários</p> : null}
      <ul className="plano-recursos">
        <li>{mensagens}</li>
        {(RECURSOS[plano.id] ?? []).map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
      {plano.por_usuario ? (
        <div className="plano-usuarios">
          <label htmlFor={`usuarios-${plano.id}`}>Usuários</label>
          <div className="contador">
            <button type="button" aria-label="Menos um usuário" disabled={usuarios <= minimo} onClick={() => mudar(usuarios - 1)}>
              −
            </button>
            <input
              id={`usuarios-${plano.id}`}
              type="number"
              inputMode="numeric"
              min={minimo}
              max={MAXIMO_USUARIOS}
              value={usuarios}
              onChange={(event) => mudar(Number(event.target.value))}
            />
            <button type="button" aria-label="Mais um usuário" disabled={usuarios >= MAXIMO_USUARIOS} onClick={() => mudar(usuarios + 1)}>
              +
            </button>
          </div>
          <p className="plano-total">
            {total.toLocaleString("pt-BR", { style: "currency", currency: "BRL" })} por mês · {(plano.mensagens ?? 0) * usuarios} mensagens
          </p>
        </div>
      ) : null}
      {aviso ? <p className="erro" role="alert">{aviso}</p> : null}
      <button
        type="button"
        className="acao"
        disabled={assinando}
        aria-busy={assinando}
        onClick={() => onAssinar(plano.id, plano.por_usuario ? usuarios : 1)}
      >
        {assinando ? (
          <Esqueleto className="esqueleto-no-botao" />
        ) : (
          <>
            Assinar
            <Icon nome="seta" />
          </>
        )}
      </button>
    </article>
  );
}
