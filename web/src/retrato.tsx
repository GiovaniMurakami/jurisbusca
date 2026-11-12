import {
  animate,
  motion,
  useMotionValue,
  useReducedMotion,
  useTransform,
  type AnimationPlaybackControls,
} from "motion/react";
import { useEffect, useRef, type CSSProperties, type PointerEvent as EventoDePonteiro } from "react";

const VOLTA = 360;
const MOLA = { type: "spring", stiffness: 170, damping: 24 } as const;
const OLHAR_LADO = 30;
const OLHAR_ALTO = 18;
const ALCANCE = 240;
/** O cubo descansa visto um pouco de cima e de lado, para o topo e uma face lateral aparecerem. */
const REPOUSO_ALTO = -18;
const REPOUSO_LADO = -24;

type Ato = "piscar" | "pular" | "olhar" | "girar" | "rolar";

const ATOS: [Ato, number][] = [
  ["piscar", 0.36],
  ["pular", 0.22],
  ["olhar", 0.18],
  ["girar", 0.14],
  ["rolar", 0.1],
];

function sortearAto(): Ato {
  let sorte = Math.random();
  for (const [ato, peso] of ATOS) {
    sorte -= peso;
    if (sorte <= 0) return ato;
  }
  return "piscar";
}

type Ator = { agir: (ato: Ato) => void; visivel: boolean };

/** Só um avatar se mexe por vez: o mais novo que está na tela, a cada poucos segundos. */
const atores: Ator[] = [];
let relogio = 0;

function agendar() {
  window.clearTimeout(relogio);
  if (atores.length === 0) return;
  relogio = window.setTimeout(() => {
    if (!document.hidden) {
      for (let indice = atores.length - 1; indice >= 0; indice -= 1) {
        if (!atores[indice].visivel) continue;
        atores[indice].agir(sortearAto());
        break;
      }
    }
    agendar();
  }, 4000 + Math.random() * 4000);
}

function entrarEmCena(ator: Ator) {
  atores.push(ator);
  if (atores.length === 1) agendar();
  return () => {
    atores.splice(atores.indexOf(ator), 1);
    if (atores.length === 0) window.clearTimeout(relogio);
  };
}

type Ouvinte = (x: number, y: number) => void;

const ouvintes = new Set<Ouvinte>();

function avisarPonteiro(event: PointerEvent) {
  if (event.pointerType !== "mouse") return;
  for (const ouvir of ouvintes) ouvir(event.clientX, event.clientY);
}

/** Um só ouvinte na janela para todos os avatares que estão na tela. */
function seguirPonteiro(ouvir: Ouvinte) {
  if (ouvintes.size === 0) window.addEventListener("pointermove", avisarPonteiro, { passive: true });
  ouvintes.add(ouvir);
  return () => {
    ouvintes.delete(ouvir);
    if (ouvintes.size === 0) window.removeEventListener("pointermove", avisarPonteiro);
  };
}

/** Onde o giro para: o embalo do arrasto, com a desaceleração da rolagem. */
function projetar(velocidade: number) {
  return ((velocidade / 1000) * 0.998) / (1 - 0.998);
}

/** O avatar do JurisBusca: um cubo com dois olhos que pisca, pula, olha em volta, gira e rola. */
export function Retrato({
  grande = false,
  nome = false,
  girando = false,
}: {
  grande?: boolean;
  nome?: boolean;
  girando?: boolean;
}) {
  const lado = grande ? 72 : 36;
  const reduzir = useReducedMotion() ?? false;
  const ref = useRef<HTMLSpanElement>(null);
  const giro = useMotionValue(0);
  const inclinacao = useMotionValue(0);
  const salto = useMotionValue(0);
  const achato = useMotionValue(1);
  const olhos = useMotionValue(1);
  const base = useRef(0);
  const olhar = useRef({ giro: 0, inclinacao: 0 });
  const girandoRef = useRef(girando);
  const rolando = useRef(false);
  const arrasto = useRef<{ id: number; x: number; inicio: number; moveu: boolean; trilha: { x: number; t: number }[] } | null>(null);

  const corpo = useTransform(
    [giro, inclinacao],
    ([g, i]: number[]) =>
      `perspective(${lado * 5}px) rotateX(${REPOUSO_ALTO + i}deg) rotateY(${REPOUSO_LADO + g}deg)`,
  );
  const pulo = useTransform(
    [salto, achato],
    ([s, a]: number[]) => `translateY(${s * lado}px) scale(${1 + (1 - a) * 0.6}, ${a})`,
  );

  function assentar(velocidade = 0) {
    animate(giro, base.current + olhar.current.giro, { ...MOLA, velocity: velocidade });
    animate(inclinacao, olhar.current.inclinacao, MOLA);
  }

  function agir(ato: Ato) {
    if (reduzir || girandoRef.current || arrasto.current || rolando.current) return;
    if (ato === "piscar") {
      animate(olhos, [1, 0.1, 1, 1, 0.1, 1], { duration: 0.5, times: [0, 0.12, 0.28, 0.6, 0.74, 0.9] });
    } else if (ato === "pular") {
      const times = [0, 0.16, 0.46, 0.74, 1];
      animate(salto, [0, 0, -0.22, 0, 0], { duration: 0.62, times, ease: "easeOut" });
      animate(achato, [1, 0.84, 1.08, 0.9, 1], { duration: 0.62, times, ease: "easeOut" });
    } else if (ato === "olhar") {
      const centro = base.current + olhar.current.giro;
      animate(giro, [giro.get(), centro + 28, centro + 28, centro - 28, centro - 28, centro], {
        duration: 1.6,
        times: [0, 0.18, 0.36, 0.6, 0.8, 1],
        ease: "easeInOut",
      });
    } else if (ato === "rolar") {
      rolando.current = true;
      const inicio = inclinacao.get();
      animate(salto, [0, -0.3, 0], { duration: 0.8, ease: "easeOut" });
      animate(inclinacao, [inicio, inicio - VOLTA], { duration: 0.8, ease: [0.65, 0, 0.35, 1] }).then(() => {
        inclinacao.jump(inicio);
        rolando.current = false;
      });
    } else {
      base.current += VOLTA;
      assentar();
    }
  }

  useEffect(() => {
    girandoRef.current = girando;
    if (!girando || reduzir) return;
    animate(inclinacao, 0, MOLA);
    const inicio = giro.get();
    const controle: AnimationPlaybackControls = animate(giro, [inicio, inicio + VOLTA], {
      duration: 1.4,
      ease: "linear",
      repeat: Infinity,
    });
    const quique: AnimationPlaybackControls = animate(salto, [0, -0.12, 0], {
      duration: 0.7,
      ease: "easeInOut",
      repeat: Infinity,
    });
    return () => {
      controle.stop();
      quique.stop();
      animate(salto, 0, MOLA);
      base.current = Math.ceil(giro.get() / VOLTA) * VOLTA;
      assentar();
    };
  }, [girando, reduzir]);

  useEffect(() => {
    const elemento = ref.current;
    if (!elemento || reduzir) return;
    const ator: Ator = { agir, visivel: false };
    const sair = entrarEmCena(ator);
    const fino = window.matchMedia("(hover: hover) and (pointer: fine)").matches;
    const ouvir: Ouvinte = (x, y) => {
      if (arrasto.current || girandoRef.current || rolando.current) return;
      const caixa = elemento.getBoundingClientRect();
      olhar.current = {
        giro: OLHAR_LADO * Math.tanh((x - (caixa.left + caixa.width / 2)) / ALCANCE),
        inclinacao: -OLHAR_ALTO * Math.tanh((y - (caixa.top + caixa.height / 2)) / ALCANCE),
      };
      assentar();
    };
    let parar: (() => void) | null = null;
    const vista = new IntersectionObserver(([entrada]) => {
      ator.visivel = entrada.isIntersecting;
      parar?.();
      parar = fino && entrada.isIntersecting ? seguirPonteiro(ouvir) : null;
    });
    vista.observe(elemento);
    return () => {
      vista.disconnect();
      parar?.();
      sair();
    };
  }, [reduzir]);

  function pegar(event: EventoDePonteiro<HTMLSpanElement>) {
    if (reduzir || girandoRef.current) return;
    event.currentTarget.setPointerCapture(event.pointerId);
    giro.stop();
    arrasto.current = {
      id: event.pointerId,
      x: event.clientX,
      inicio: giro.get(),
      moveu: false,
      trilha: [{ x: event.clientX, t: event.timeStamp }],
    };
  }

  function mover(event: EventoDePonteiro<HTMLSpanElement>) {
    const atual = arrasto.current;
    if (!atual || atual.id !== event.pointerId) return;
    const dx = event.clientX - atual.x;
    if (Math.abs(dx) > 3) atual.moveu = true;
    giro.set(atual.inicio + dx * (VOLTA / (lado * 3)));
    atual.trilha.push({ x: event.clientX, t: event.timeStamp });
    if (atual.trilha.length > 5) atual.trilha.shift();
  }

  function soltar(event: EventoDePonteiro<HTMLSpanElement>) {
    const atual = arrasto.current;
    if (!atual || atual.id !== event.pointerId) return;
    arrasto.current = null;
    if (!atual.moveu) {
      base.current = Math.round(giro.get() / VOLTA) * VOLTA;
      agir("pular");
      base.current += VOLTA;
      assentar();
      return;
    }
    const primeiro = atual.trilha[0];
    const ultimo = atual.trilha[atual.trilha.length - 1];
    const tempo = Math.max(ultimo.t - primeiro.t, 1);
    const velocidade = ((ultimo.x - primeiro.x) / tempo) * 1000 * (VOLTA / (lado * 3));
    base.current = Math.round((giro.get() + projetar(velocidade)) / VOLTA) * VOLTA;
    assentar(velocidade);
  }

  return (
    <span
      ref={ref}
      className={grande ? "perfil grande" : "perfil"}
      style={{ width: lado, height: lado, "--aresta": `${Math.round(lado * 0.74)}px` } as CSSProperties}
      role={nome ? "img" : undefined}
      aria-label={nome ? "JurisBusca" : undefined}
      aria-hidden={nome ? undefined : true}
      onPointerDown={pegar}
      onPointerMove={mover}
      onPointerUp={soltar}
      onPointerCancel={soltar}
    >
      <motion.span className="perfil-salto" style={{ transform: pulo }}>
        <motion.span className="perfil-corpo" style={{ transform: corpo }}>
          <span className="perfil-face perfil-frente">
            <svg viewBox="0 0 32 32" aria-hidden="true">
              <motion.g className="perfil-olhos" style={{ scaleY: olhos }}>
                <rect x="8.5" y="11" width="4.5" height="7" rx="2.25" />
                <rect x="19" y="11" width="4.5" height="7" rx="2.25" />
              </motion.g>
            </svg>
          </span>
          <span className="perfil-face perfil-verso" />
          <span className="perfil-face perfil-direita" />
          <span className="perfil-face perfil-esquerda" />
          <span className="perfil-face perfil-topo" />
          <span className="perfil-face perfil-base" />
        </motion.span>
      </motion.span>
    </span>
  );
}
