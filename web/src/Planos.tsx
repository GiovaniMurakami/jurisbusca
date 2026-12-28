import { useEffect, useState } from "react";
import { api } from "./api";
import { Badge } from "@/components/badge";
import { RichButton } from "@/components/rich-button";
import { abrirCheckout, MAXIMO_USUARIOS, PLANOS_PADRAO, type Plano } from "./billing";
import { Icon } from "./icons";
import { Esqueleto, EsqueletoPlano } from "./Skeleton";

const DESTAQUE = "profissional";

/** As mesmas linhas, na mesma ordem, em todos os cartões; o que o plano não inclui aparece apagado. */
const LINHAS: { rotulo: (plano: Plano) => string; inclui: (plano: Plano) => boolean }[] = [
  { rotulo: mensagensDoPlano, inclui: () => true },
  { rotulo: () => "Todos os tribunais", inclui: () => true },
  { rotulo: () => "Citação e exportação", inclui: () => true },
  { rotulo: () => "IA conectada", inclui: (plano) => plano.mcp !== false },
  { rotulo: () => "Petição anexada", inclui: (plano) => plano.peticao !== false },
  { rotulo: () => "Equipe e convites", inclui: (plano) => Boolean(plano.por_usuario) },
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
    return "sem cartão";
  }
  if (plano.descontoPrimeiroMes && plano.primeiroMesCentavos != null) {
    const cheio = plano.por_usuario
      ? `${reais(plano.centavos)}/usuário a partir do 2º · mín. ${minimo}`
      : `${reais(plano.centavos)}/mês a partir do 2º`;
    return `1º mês com ${plano.descontoPrimeiroMes}% OFF · ${cheio}`;
  }
  return plano.por_usuario ? `por usuário/mês · mín. ${minimo}` : "por mês";
}

/** Preço do cartão: sempre na mesma base do riscado (por usuário no Escritório). */
function precoEmDestaque(plano: Plano) {
  if (plano.gratuito) {
    return reais(0);
  }
  if (plano.primeiroMesCentavos != null) {
    return reais(plano.primeiroMesCentavos);
  }
  return reais(plano.centavos);
}

function sufixoDoPreco(plano: Plano) {
  if (plano.gratuito) return "";
  return plano.por_usuario ? "/usuário" : "";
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
  const cor = destaque ? "blue" : "default";

  function mudar(valor: number) {
    setUsuarios(Math.min(MAXIMO_USUARIOS, Math.max(minimo, Number.isFinite(valor) ? Math.round(valor) : minimo)));
  }

  return (
    <article className="plano" data-destaque={destaque || undefined} aria-label={`Plano ${plano.nome}`}>
      <div className="plano-topo">
        <p className="olho">
          {plano.nome}
          {destaque ? <Badge variant="blue">Recomendado</Badge> : <span className="plano-selo-espaco" aria-hidden="true" />}
        </p>
      </div>
      <div className="plano-preco">
        <p className="preco">
          {precoEmDestaque(plano)}
          {sufixoDoPreco(plano) ? <span className="plano-unidade">{sufixoDoPreco(plano)}</span> : null}
        </p>
        {plano.descontoPrimeiroMes && !plano.gratuito ? (
          <p className="plano-riscado" aria-label={`Preço regular ${reais(plano.centavos)}${sufixoDoPreco(plano)}`}>
            de {reais(plano.centavos)}
            {sufixoDoPreco(plano)}
          </p>
        ) : (
          <p className="plano-riscado plano-riscado-vazio" aria-hidden="true">
            &nbsp;
          </p>
        )}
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
            <div className="plano-usuarios-linha">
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
            </div>
            <p className="plano-total">
              {plano.primeiroMesCentavos != null
                ? `${reais(plano.primeiroMesCentavos * usuarios)} no 1º mês · depois ${reais(plano.centavos * usuarios)}/mês`
                : `${reais(plano.centavos * usuarios)}/mês`}
              {" · "}
              {((plano.mensagens ?? 0) * usuarios).toLocaleString("pt-BR")} mensagens
            </p>
          </div>
        ) : null}
        {aviso ? <p className="erro" role="alert">{aviso}</p> : null}
        {plano.gratuito ? (
          <RichButton color={cor} size="lg" className="plano-cta w-full min-w-0 max-w-full rounded-full !px-3 !text-sm sm:!px-4 sm:!text-base" onClick={onGratis}>
            Começar grátis
            <Icon nome="seta" />
          </RichButton>
        ) : (
          <RichButton
            color={cor}
            size="lg"
            className="plano-cta w-full min-w-0 max-w-full rounded-full !px-3 !text-sm sm:!px-4 sm:!text-base"
            disabled={assinando}
            aria-busy={assinando}
            onClick={() => onAssinar(plano.id, plano.por_usuario ? usuarios : 1)}
          >
            {assinando ? (
              <Esqueleto className="esqueleto-no-botao" />
            ) : (
              <>
                {plano.descontoPrimeiroMes ? `Assinar · ${plano.descontoPrimeiroMes}% OFF` : "Assinar"}
                <Icon nome="seta" />
              </>
            )}
          </RichButton>
        )}
      </div>
    </article>
  );
}
