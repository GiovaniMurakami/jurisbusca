import { useEffect, useId, useRef, type CSSProperties, type PointerEvent, type ReactNode } from "react";
import { SUPORTA_ANCORA, SUPORTA_HINT, SUPORTA_INTEREST } from "./suporte";

/** Um botão com uma dica ancorada: abre no ponteiro, no foco e no toque. */
export function Dica({ className, rotulo, children }: { className: string; rotulo: ReactNode; children: ReactNode }) {
  const id = `dica-${useId().replace(/[^a-zA-Z0-9_-]/g, "")}`;
  const ancora = `--${id}`;
  const botao = useRef<HTMLButtonElement>(null);
  const caixa = useRef<HTMLDivElement>(null);
  const espera = useRef(0);

  useEffect(() => () => window.clearTimeout(espera.current), []);

  function aberta(): boolean {
    return Boolean(caixa.current?.matches(":popover-open"));
  }

  function posicionar() {
    const alvo = botao.current;
    const dica = caixa.current;
    if (SUPORTA_ANCORA || !alvo || !dica) {
      return;
    }
    const lugar = alvo.getBoundingClientRect();
    let topo = lugar.top - dica.offsetHeight - 6;
    if (topo < 8) {
      topo = lugar.bottom + 6;
    }
    dica.style.top = `${topo}px`;
    dica.style.left = `${Math.max(8, Math.min(lugar.left, window.innerWidth - dica.offsetWidth - 8))}px`;
  }

  function abrir() {
    const dica = caixa.current;
    if (!dica || aberta()) {
      return;
    }
    try {
      (dica.showPopover as (opcoes?: { source?: HTMLElement }) => void).call(dica, { source: botao.current ?? undefined });
    } catch {
      dica.showPopover();
    }
    posicionar();
  }

  function fechar() {
    if (aberta()) {
      caixa.current?.hidePopover();
    }
  }

  function depois(fazer: () => void, ms: number) {
    window.clearTimeout(espera.current);
    espera.current = window.setTimeout(fazer, ms);
  }

  const declarativo = SUPORTA_INTEREST ? { interestfor: id } : {};
  const porEventos = SUPORTA_INTEREST
    ? {}
    : {
        onPointerEnter: (event: PointerEvent) => {
          if (event.pointerType === "mouse") {
            depois(abrir, 250);
          }
        },
        onPointerLeave: () => depois(fechar, 120),
        onFocus: () => depois(abrir, 0),
        onBlur: () => depois(fechar, 120),
      };

  return (
    <>
      <button
        ref={botao}
        type="button"
        className={className}
        style={{ anchorName: ancora } as CSSProperties}
        aria-describedby={id}
        onClick={() => {
          window.clearTimeout(espera.current);
          if (aberta()) {
            fechar();
          } else {
            abrir();
          }
        }}
        {...(declarativo as object)}
        {...porEventos}
      >
        {rotulo}
      </button>
      <div
        ref={caixa}
        id={id}
        className="dica"
        role="tooltip"
        style={{ positionAnchor: ancora } as CSSProperties}
        onPointerEnter={() => window.clearTimeout(espera.current)}
        onPointerLeave={() => depois(fechar, 120)}
        {...({ popover: SUPORTA_HINT ? "hint" : "manual" } as object)}
      >
        {children}
      </div>
    </>
  );
}
