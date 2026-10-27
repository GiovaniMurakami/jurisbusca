import { useEffect, useState } from "react";
import { api } from "./api";
import { abrirCheckout, MAXIMO_USUARIOS, PLANOS_PADRAO, type Plano } from "./billing";
import { Icon } from "./icons";
import { Esqueleto, EsqueletoPlano } from "./Skeleton";

const PARA: Record<string, string> = {
  gratis: "Para conhecer a pesquisa.",
  entrada: "Para consultas ocasionais.",
  profissional: "Para quem pesquisa toda semana.",
  escritorio: "Para equipes de 3 a 50 pessoas.",
};

const DESTAQUE = "profissional";

/** As mesmas linhas, na mesma ordem, em todos os cartões; o que o plano não inclui aparece apagado. */
const LINHAS: { rotulo: (plano: Plano) => string; inclui: (plano: Plano) => boolean }[] = [
  { rotulo: mensagensDoPlano, inclui: () => true },
  { rotulo: () => "TJSP, outros tribunais de justiça e os 24 TRTs", inclui: () => true },
  { rotulo: () => "Citação conferida, cópia e exportação", inclui: () => true },
  { rotulo: () => "Conexão com Claude, ChatGPT, Cursor e VS Code", inclui: (plano) => plano.mcp !== false },
  { rotulo: () => "Anexar petição", inclui: (plano) => plano.peticao !== false },
  { rotulo: () => "Franquia somada e convites da equipe", inclui: (plano) => Boolean(plano.por_usuario) },
];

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
  const visiveis = planos.filter((plano) => !plano.gratuito || (!compacta && onGratis));
  return (
    <div className={compacta ? "planos-lista compacta" : "planos-lista"}>
      {prontos ? null : <EsqueletoPlano />}
      {visiveis.map((plano) => (
        <CartaoDePlano
          key={plano.id}
          plano={plano}
          destaque={!compacta && plano.id === DESTAQUE}
          assinando={assinando === plano.id}
          aviso={aviso.plano === plano.id ? aviso.texto : ""}
          onAssinar={onAssinar}
          onGratis={onGratis}
        />
      ))}
    </div>
  );
}

function mensagensDoPlano(plano: Plano) {
  if (plano.ilimitado) {
    return "Mensagens ilimitadas";
  }
  return plano.por_usuario ? `${plano.mensagens} mensagens por usuário` : `${plano.mensagens} mensagens por mês`;
}

function reais(centavos: number) {
  return (centavos / 100).toLocaleString("pt-BR", {
    style: "currency",
    currency: "BRL",
    minimumFractionDigits: centavos % 100 ? 2 : 0,
  });
}

function notaDoPreco(plano: Plano, minimo: number) {
  if (plano.gratuito) {
    return "sem cartão, renova todo mês";
  }
  return plano.por_usuario ? `por usuário, por mês · mínimo de ${minimo}` : "por mês";
}

/** Quatro faixas em todo cartão: o nome, o preço, os recursos e a ação. Na página, elas se alinham entre os cartões. */
function CartaoDePlano({
  plano,
  destaque,
  assinando,
  aviso,
  onAssinar,
  onGratis,
}: {
  plano: Plano;
  destaque: boolean;
  assinando: boolean;
  aviso: string;
  onAssinar: (plano: string, usuarios: number) => void;
  onGratis?: () => void;
}) {
  const minimo = plano.minimo_usuarios ?? 1;
  const [usuarios, setUsuarios] = useState(minimo);
  const classe = destaque ? "acao" : "acao suave";

  function mudar(valor: number) {
    setUsuarios(Math.min(MAXIMO_USUARIOS, Math.max(minimo, Number.isFinite(valor) ? Math.round(valor) : minimo)));
  }

  return (
    <article className="plano" data-destaque={destaque || undefined} aria-label={`Plano ${plano.nome}`}>
      <div className="plano-topo">
        <p className="olho">
          {plano.nome}
          {destaque ? <span className="plano-selo">Recomendado</span> : null}
        </p>
        <p className="plano-para">{PARA[plano.id] ?? ""}</p>
      </div>
      <div className="plano-preco">
        <p className="preco">{reais(plano.centavos)}</p>
        <p className="plano-nota">{notaDoPreco(plano, minimo)}</p>
      </div>
      <ul className="plano-recursos">
        {LINHAS.map((linha, indice) => {
          const inclui = linha.inclui(plano);
          return (
            <li key={indice} data-inclui={inclui ? undefined : "nao"}>
              {inclui ? null : <span className="sr">Não inclui: </span>}
              {linha.rotulo(plano)}
            </li>
          );
        })}
      </ul>
      <div className="plano-rodape">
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
              {reais(plano.centavos * usuarios)}/mês · {((plano.mensagens ?? 0) * usuarios).toLocaleString("pt-BR")} mensagens
            </p>
          </div>
        ) : null}
        {aviso ? <p className="erro" role="alert">{aviso}</p> : null}
        {plano.gratuito ? (
          <button type="button" className={classe} onClick={onGratis}>
            Começar grátis
            <Icon nome="seta" />
          </button>
        ) : (
          <button
            type="button"
            className={classe}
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
        )}
      </div>
    </article>
  );
}
