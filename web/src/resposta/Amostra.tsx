import { useEffect, useId, useRef, useState, type CSSProperties, type PointerEvent } from "react";
import { conferir, lerDecisao, type Decisao } from "../citacao";
import { Icon } from "../icons";
import { BlocoDaDecisao, Selo } from "./Decisao";

/** Linhas visíveis com a amostra fechada; as outras abrem com Ver todas. */
const LINHAS = 5;

const SUPORTA_INTEREST = typeof HTMLButtonElement !== "undefined" && "interestForElement" in HTMLButtonElement.prototype;
const SUPORTA_HINT = (() => {
  if (typeof document === "undefined") {
    return false;
  }
  const teste = document.createElement("div");
  teste.setAttribute("popover", "hint");
  return teste.popover === "hint";
})();
const SUPORTA_ANCORA = typeof CSS !== "undefined" && CSS.supports("position-area: block-end");

/** As decisões fechadas da busca ampla: o título, uma linha por decisão e a prévia da ementa. */
export function Amostra({ ocultas, termos, tribunal }: { ocultas: string[]; termos: string[]; tribunal: string }) {
  const base = useId().replace(/[^a-zA-Z0-9_-]/g, "");
  const ref = useRef<HTMLDetailsElement>(null);
  const [aberta, setAberta] = useState(false);
  const decisoes = ocultas.map(lerDecisao);
  const titulo = ocultas.length === 1 ? "Outra decisão da amostra" : `Outras ${ocultas.length} decisões da amostra`;

  function mostrar(index?: number) {
    const amostra = ref.current;
    if (!amostra) {
      return;
    }
    amostra.open = true;
    setAberta(true);
    if (index === undefined) {
      return;
    }
    window.requestAnimationFrame(() => {
      const alvo = document.getElementById(`${base}-oculta-${index}`);
      const suave = !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      alvo?.scrollIntoView({ block: "start", behavior: suave ? "smooth" : "auto" });
      alvo?.focus({ preventScroll: true });
    });
  }

  return (
    <section className="amostra-bloco" aria-label={titulo}>
      <details className="fechadas" ref={ref} onToggle={(event) => setAberta(event.currentTarget.open)}>
        <summary>{titulo}</summary>
        {ocultas.map((decisao, index) => (
          <BlocoDaDecisao
            texto={decisao}
            termos={termos}
            tribunal={tribunal}
            id={`${base}-oculta-${index}`}
            key={`oculta-${index}`}
          />
        ))}
      </details>
      {aberta ? null : (
        <>
          <ul className="previas">
            {decisoes.slice(0, LINHAS).map((decisao, index) =>
              decisao.processo ? (
                <Previa
                  key={`${decisao.processo}-${index}`}
                  decisao={decisao}
                  tribunal={tribunal}
                  id={`${base}-previa-${index}`}
                  onEscolher={() => mostrar(index)}
                />
              ) : null,
            )}
          </ul>
          {decisoes.length > LINHAS ? (
            <button type="button" className="previas-todas" onClick={() => mostrar()}>
              Ver todas as {decisoes.length}
            </button>
          ) : null}
        </>
      )}
    </section>
  );
}

function Previa({
  decisao,
  tribunal,
  id,
  onEscolher,
}: {
  decisao: Decisao;
  tribunal: string;
  id: string;
  onEscolher: () => void;
}) {
  const botao = useRef<HTMLButtonElement>(null);
  const cartao = useRef<HTMLDivElement>(null);
  const espera = useRef(0);
  const conferencia = conferir(decisao, tribunal);
  const ancora = `--${id}`;
  const resumo = [decisao.classe, decisao.data].filter(Boolean).join(" · ");
  const meta = [decisao.classe, decisao.orgao, decisao.data].filter(Boolean).join(" · ");
  const ementa = decisao.ementa.length > 280 ? `${decisao.ementa.slice(0, 280).trimEnd()}…` : decisao.ementa;

  useEffect(() => () => window.clearTimeout(espera.current), []);

  function aberto(): boolean {
    return Boolean(cartao.current?.matches(":popover-open"));
  }

  function posicionar() {
    const alvo = botao.current;
    const caixa = cartao.current;
    if (SUPORTA_ANCORA || !alvo || !caixa) {
      return;
    }
    const lugar = alvo.getBoundingClientRect();
    const altura = caixa.offsetHeight;
    const largura = caixa.offsetWidth;
    let topo = lugar.bottom + 6;
    if (topo + altura > window.innerHeight - 8) {
      topo = Math.max(8, lugar.top - altura - 6);
    }
    const esquerda = Math.max(8, Math.min(lugar.left, window.innerWidth - largura - 8));
    caixa.style.top = `${topo}px`;
    caixa.style.left = `${esquerda}px`;
  }

  function mostrar() {
    window.clearTimeout(espera.current);
    espera.current = window.setTimeout(() => {
      const caixa = cartao.current;
      if (!caixa || aberto()) {
        return;
      }
      try {
        (caixa.showPopover as (opcoes?: { source?: HTMLElement }) => void).call(caixa, { source: botao.current ?? undefined });
      } catch {
        caixa.showPopover();
      }
      posicionar();
    }, 280);
  }

  function esconder() {
    window.clearTimeout(espera.current);
    espera.current = window.setTimeout(() => {
      if (aberto()) {
        cartao.current?.hidePopover();
      }
    }, 140);
  }

  const declarativo = SUPORTA_INTEREST ? { interestfor: id } : {};
  const porEventos = SUPORTA_INTEREST
    ? {}
    : {
        onPointerEnter: (event: PointerEvent) => {
          if (event.pointerType === "mouse") {
            mostrar();
          }
        },
        onPointerLeave: esconder,
        onFocus: mostrar,
        onBlur: esconder,
      };

  return (
    <li>
      <button
        ref={botao}
        type="button"
        className="previa-linha"
        style={{ anchorName: ancora } as CSSProperties}
        aria-describedby={id}
        onClick={() => {
          window.clearTimeout(espera.current);
          if (aberto()) {
            cartao.current?.hidePopover();
          }
          onEscolher();
        }}
        {...(declarativo as object)}
        {...porEventos}
      >
        <span className="previa-numero">{decisao.processo}</span>
        {resumo ? <span className="previa-resumo">{resumo}</span> : null}
        {conferencia && !conferencia.ok ? (
          <span className="previa-alerta" title={conferencia.motivo}>
            <Icon nome="fechar" />
            <span className="sr">Conferir: {conferencia.motivo}</span>
          </span>
        ) : null}
      </button>
      <div
        ref={cartao}
        id={id}
        className="previa"
        role="tooltip"
        style={{ positionAnchor: ancora } as CSSProperties}
        onPointerEnter={() => window.clearTimeout(espera.current)}
        onPointerLeave={esconder}
        {...({ popover: SUPORTA_HINT ? "hint" : "manual" } as object)}
      >
        <strong className="previa-processo">{decisao.processo}</strong>
        {conferencia ? <Selo ok={conferencia.ok} motivo={conferencia.motivo} /> : null}
        {meta ? <span className="previa-meta">{meta}</span> : null}
        {decisao.relator ? <span className="previa-meta">Relator: {decisao.relator}</span> : null}
        {ementa ? <span className="previa-ementa">{ementa}</span> : null}
      </div>
    </li>
  );
}
