import { useEffect, useRef, useState } from "react";
import { ApiError } from "../api";
import { alterarRenovacao, type Assinatura } from "../billing";
import { gravarCache } from "../cache";
import { useArrastar, useEstreito, useFechar, usePresenca } from "../gestos";
import { ListaDePlanos, useAssinar, usePlanos } from "../Planos";
import { Esqueleto, EsqueletoPainel } from "../Skeleton";
import { Consumo } from "./Consumo";
import { PainelDoEscritorio } from "./Escritorio";

type Renovando = "" | "manter" | "cancelar";

/** O painel do plano, com a renovação, a conexão de uma IA e o apagar conta. */
export function Plano({
  aberto,
  email,
  assinatura,
  onAssinatura,
  onFechar,
  onApagar,
  onUnauthorized,
}: {
  aberto: boolean;
  email: string;
  assinatura: Assinatura | null | undefined;
  onAssinatura: (assinatura: Assinatura | null) => void;
  onFechar: () => void;
  onApagar: () => void;
  onUnauthorized: () => void;
}) {
  const [confirmar, setConfirmar] = useState(false);
  const [renovando, setRenovando] = useState<Renovando>("");
  const [aviso, setAviso] = useState("");
  const [falha, setFalha] = useState("");
  const renovandoRef = useRef(false);

  useEffect(() => {
    if (aberto) {
      setAviso("");
      setFalha("");
    }
  }, [aberto]);

  function fechar() {
    onFechar();
    setConfirmar(false);
    setAviso("");
    setFalha("");
  }

  async function renovar(manter: boolean) {
    if (renovandoRef.current) {
      return;
    }
    setFalha("");
    if (!manter && !confirmar) {
      setConfirmar(true);
      setAviso("Toque de novo para cancelar a renovação.");
      return;
    }
    renovandoRef.current = true;
    setAviso("");
    setRenovando(manter ? "manter" : "cancelar");
    try {
      const seguinte = await alterarRenovacao(manter);
      onAssinatura(seguinte);
      gravarCache(`${email}:me`, seguinte);
      setConfirmar(false);
      setAviso(manter ? "A renovação foi mantida." : "A renovação foi cancelada.");
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        onUnauthorized();
        return;
      }
      setFalha(error instanceof Error ? error.message : "Não foi possível alterar a renovação.");
    } finally {
      renovandoRef.current = false;
      setRenovando("");
    }
  }

  return (
    <PainelPlano
      aberto={aberto}
      assinatura={assinatura}
      confirmar={confirmar}
      renovando={renovando}
      aviso={aviso}
      falha={falha}
      onFechar={fechar}
      onApagar={onApagar}
      onRenovar={(manter) => void renovar(manter)}
      onAssinatura={(seguinte) => {
        onAssinatura(seguinte);
        gravarCache(`${email}:me`, seguinte);
      }}
    />
  );
}

type PropsDoPlano = {
  assinatura: Assinatura | null | undefined;
  confirmar: boolean;
  renovando: Renovando;
  aviso: string;
  falha: string;
  onFechar: () => void;
  onApagar: () => void;
  onRenovar: (manter: boolean) => void;
  onAssinatura: (assinatura: Assinatura | null) => void;
};

function PainelPlano({ aberto, ...props }: PropsDoPlano & { aberto: boolean }) {
  const { montado, estado } = usePresenca(aberto, 260);
  useFechar(aberto && props.renovando === "", props.onFechar);
  if (!montado) {
    return null;
  }
  return <CartaoDoPlano {...props} estado={estado} />;
}

function CartaoDoPlano({
  assinatura,
  confirmar,
  renovando,
  aviso,
  falha,
  onFechar,
  onApagar,
  onRenovar,
  onAssinatura,
  estado,
}: PropsDoPlano & { estado: "aberto" | "fechado" }) {
  const cartaoRef = useRef<HTMLDivElement>(null);
  const estreito = useEstreito();
  useArrastar(cartaoRef, { eixo: "y", sentido: 1, aoDispensar: onFechar, alca: ".painel-alca", ativo: estreito && renovando === "" });
  const ate = assinatura ? dataPorExtenso(assinatura.ate) : "";
  const andamento = renovando === "manter" ? "Mantendo a renovação…" : renovando === "cancelar" ? "Cancelando a renovação…" : "";
  return (
    <div className="painel" data-estado={estado} role="presentation" onClick={renovando ? undefined : onFechar}>
      <div
        ref={cartaoRef}
        className="painel-cartao"
        role="dialog"
        aria-modal="true"
        aria-labelledby="plano-titulo"
        aria-busy={renovando !== ""}
        data-estado={estado}
        onClick={(event) => event.stopPropagation()}
      >
        <div className="painel-alca" aria-hidden="true" />
        <p className="olho">Seu plano</p>
        <h2 id="plano-titulo">
          {assinatura === undefined ? (
            <>
              <span className="sr">Carregando o plano</span>
              <Esqueleto className="esqueleto-titulo" />
            </>
          ) : assinatura ? (
            assinatura.nome
          ) : (
            "Sem plano"
          )}
        </h2>
        {assinatura === undefined ? (
          <EsqueletoPainel />
        ) : assinatura ? (
          <>
            {assinatura.gratuito ? (
              <p>Sem custo. A franquia volta em {ate}.</p>
            ) : assinatura.gerenciavel === false ? (
              <p>O plano segue até {ate}.</p>
            ) : (
              <>
                <p>{assinatura.preco} por mês.</p>
                <p>{assinatura.renova ? `A renovação é em ${ate}.` : `A renovação está cancelada. O plano segue até ${ate}.`}</p>
              </>
            )}
            <Consumo assinatura={assinatura} />
            {andamento ? (
              <p className="painel-status" role="status">
                <span className="sr">{andamento}</span>
                <Esqueleto className="esqueleto-linha media" />
              </p>
            ) : null}
            {falha ? <p className="erro" role="alert">{falha}</p> : null}
            {!andamento && !falha && aviso ? <p className="painel-status" role="status">{aviso}</p> : null}
            {assinatura.gratuito ? (
              <>
                <p>Para mais mensagens, a conexão com uma IA ou a petição anexada, assine um plano.</p>
                <PlanosParaAssinar />
              </>
            ) : null}
            <div className="painel-acoes">
              {assinatura.gerenciavel === false ? null : assinatura.renova ? (
                <button type="button" className={confirmar ? "perigo confirma" : "perigo"} disabled={renovando !== ""} aria-busy={renovando === "cancelar"} onClick={() => onRenovar(false)}>
                  {renovando === "cancelar" ? <Esqueleto className="esqueleto-no-botao" /> : confirmar ? "Confirmar cancelamento" : "Cancelar renovação"}
                </button>
              ) : (
                <button type="button" className="acao" disabled={renovando !== ""} aria-busy={renovando === "manter"} onClick={() => onRenovar(true)}>
                  {renovando === "manter" ? <Esqueleto className="esqueleto-no-botao" /> : "Manter renovação"}
                </button>
              )}
              <button type="button" className="secundario" disabled={renovando !== ""} onClick={onFechar}>Fechar</button>
            </div>
            {assinatura.escritorio ? <PainelDoEscritorio assinatura={assinatura} onAssinatura={onAssinatura} /> : null}
          </>
        ) : (
          <>
            <p>Escolha um plano para enviar mensagens.</p>
            <PlanosParaAssinar />
            <div className="painel-acoes">
              <button type="button" className="secundario" onClick={onFechar}>Fechar</button>
            </div>
          </>
        )}
        {assinatura !== undefined && assinatura?.mcp !== false ? (
          <div className="conexao">
            <p>
              Para pesquisar no Claude, no ChatGPT, no Cursor ou no VS Code. A IA abre o login desta conta e você autoriza, sem token para copiar.
            </p>
            <a className="secundario" href="/mcp" data-prerender="">
              Conectar uma IA
            </a>
          </div>
        ) : null}
        {assinatura !== undefined ? (
          <button type="button" className="apagar-conta" disabled={renovando !== ""} onClick={onApagar}>
            Apagar conta
          </button>
        ) : null}
      </div>
    </div>
  );
}

function dataPorExtenso(iso: string) {
  const data = new Date(iso);
  if (Number.isNaN(data.getTime())) {
    return iso;
  }
  return new Intl.DateTimeFormat("pt-BR", { dateStyle: "long" }).format(data);
}

function PlanosParaAssinar() {
  const { planos, prontos } = usePlanos();
  const { assinando, aviso, assinar } = useAssinar();
  return <ListaDePlanos planos={planos} prontos={prontos} assinando={assinando} aviso={aviso} compacta onAssinar={assinar} />;
}
