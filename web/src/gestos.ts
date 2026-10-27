import { RefObject, useEffect, useRef, useState } from "react";

type Vigia = { onclose: (() => void) | null; destroy: () => void };
type Construtor = new () => Vigia;

/** Camadas abertas sem CloseWatcher. Esc fecha só a de cima. */
const pilha: Array<{ fechar: () => void }> = [];

function aoEsc(event: KeyboardEvent) {
  if (event.key !== "Escape" || event.defaultPrevented) {
    return;
  }
  // Um <dialog> modal fecha sozinho no Esc; a camada de baixo continua aberta.
  if (document.querySelector("dialog:modal")) {
    return;
  }
  const topo = pilha[pilha.length - 1];
  if (topo) {
    event.preventDefault();
    topo.fechar();
  }
}

/**
 * Fecha a camada pelo Esc e, onde há CloseWatcher, pelo gesto de voltar do
 * Android (predictive back). O Esc cancela o evento ao fechar, e o CloseWatcher
 * não fecha a mesma camada uma segunda vez.
 */
export function useFechar(aberto: boolean, fechar: () => void) {
  const atual = useRef(fechar);
  atual.current = fechar;
  useEffect(() => {
    if (!aberto) {
      return;
    }
    const camada = { fechar: () => atual.current() };
    pilha.push(camada);
    if (pilha.length === 1) {
      window.addEventListener("keydown", aoEsc);
    }
    let vigia: Vigia | null = null;
    const Vigia = (window as unknown as { CloseWatcher?: Construtor }).CloseWatcher;
    if (Vigia) {
      try {
        vigia = new Vigia();
        vigia.onclose = () => atual.current();
      } catch {
        vigia = null;
      }
    }
    return () => {
      vigia?.destroy();
      const indice = pilha.indexOf(camada);
      if (indice >= 0) {
        pilha.splice(indice, 1);
      }
      if (pilha.length === 0) {
        window.removeEventListener("keydown", aoEsc);
      }
    };
  }, [aberto]);
}

/**
 * Mantém o elemento montado durante a saída. O estado vai a "aberto" um quadro
 * depois de montar, para a transição de entrada começar do estado fechado. Abrir
 * no meio da saída volta do ponto em que a transição estava.
 */
export function usePresenca(aberto: boolean, duracao = 260): { montado: boolean; estado: "aberto" | "fechado" } {
  const [montado, setMontado] = useState(aberto);
  const [visivel, setVisivel] = useState(aberto);
  useEffect(() => {
    if (aberto) {
      setMontado(true);
      let segundo = 0;
      const primeiro = window.requestAnimationFrame(() => {
        segundo = window.requestAnimationFrame(() => setVisivel(true));
      });
      return () => {
        window.cancelAnimationFrame(primeiro);
        window.cancelAnimationFrame(segundo);
      };
    }
    setVisivel(false);
    const timer = window.setTimeout(() => setMontado(false), duracao);
    return () => window.clearTimeout(timer);
  }, [aberto, duracao]);
  return { montado, estado: aberto && visivel ? "aberto" : "fechado" };
}

type Opcoes = {
  /** Eixo do gesto. */
  eixo: "x" | "y";
  /** 1 dispensa para a direita ou para baixo, -1 para a esquerda ou para cima, 0 nos dois sentidos. */
  sentido: 1 | -1 | 0;
  aoDispensar: () => void;
  ativo?: boolean;
  /** Fração do tamanho que dispensa ao soltar. */
  limite?: number;
  /** Seletor da alça. Sem ele, o elemento inteiro arrasta. */
  alca?: string;
};

/**
 * Arrastar para dispensar. O gesto pode começar no meio de uma transição: parte
 * da posição que o elemento tem naquele quadro. Soltar antes do limite volta pela
 * transição do CSS; uma nova arrastada interrompe essa volta.
 */
export function useArrastar(ref: RefObject<HTMLElement | null>, opcoes: Opcoes) {
  const atual = useRef(opcoes);
  atual.current = opcoes;
  useEffect(() => {
    const elemento = ref.current;
    if (!elemento || opcoes.ativo === false) {
      return;
    }
    let inicio = { x: 0, y: 0 };
    let base = 0;
    let deslocamento = 0;
    let travado: "eixo" | "outro" | null = null;
    let ponteiro: number | null = null;
    let amostras: Array<{ t: number; v: number }> = [];

    const posicaoAtual = () => {
      const matriz = new DOMMatrixReadOnly(getComputedStyle(elemento).transform);
      return atual.current.eixo === "x" ? matriz.m41 : matriz.m42;
    };

    const aplicar = (valor: number) => {
      elemento.style.transform = atual.current.eixo === "x" ? `translateX(${valor}px)` : `translateY(${valor}px)`;
      const tamanho = atual.current.eixo === "x" ? elemento.offsetWidth : elemento.offsetHeight;
      elemento.style.opacity = atual.current.eixo === "x" && atual.current.sentido === 0
        ? String(Math.max(0.2, 1 - Math.abs(valor) / tamanho))
        : "";
    };

    const soltarEstilo = () => {
      elemento.style.transition = "";
      elemento.style.transform = "";
      elemento.style.opacity = "";
      delete elemento.dataset.arrastando;
    };

    const baixo = (event: PointerEvent) => {
      const alvo = event.target as HTMLElement;
      if (event.button !== 0 || ponteiro !== null || alvo.closest("input, textarea, select, a")) {
        return;
      }
      const { alca } = atual.current;
      if (alca && !alvo.closest(alca)) {
        return;
      }
      ponteiro = event.pointerId;
      inicio = { x: event.clientX, y: event.clientY };
      base = posicaoAtual();
      deslocamento = base;
      travado = null;
      amostras = [];
    };

    const move = (event: PointerEvent) => {
      if (event.pointerId !== ponteiro) {
        return;
      }
      const dx = event.clientX - inicio.x;
      const dy = event.clientY - inicio.y;
      const { eixo, sentido } = atual.current;
      if (travado === null) {
        if (Math.hypot(dx, dy) < 8) {
          return;
        }
        const noEixo = eixo === "x" ? Math.abs(dx) > Math.abs(dy) : Math.abs(dy) > Math.abs(dx);
        travado = noEixo ? "eixo" : "outro";
        if (travado === "eixo") {
          elemento.dataset.arrastando = "";
          elemento.style.transition = "none";
          try {
            elemento.setPointerCapture(event.pointerId);
          } catch {
            // O gesto segue pelos eventos da própria camada.
          }
        }
      }
      if (travado !== "eixo") {
        return;
      }
      const bruto = base + (eixo === "x" ? dx : dy);
      const contra = sentido !== 0 && Math.sign(bruto) === -sentido;
      deslocamento = contra ? bruto / 4 : bruto;
      aplicar(deslocamento);
      amostras.push({ t: event.timeStamp, v: deslocamento });
      amostras = amostras.filter((amostra) => event.timeStamp - amostra.t < 120);
    };

    const cima = (event: PointerEvent) => {
      if (event.pointerId !== ponteiro) {
        return;
      }
      ponteiro = null;
      if (travado !== "eixo") {
        travado = null;
        return;
      }
      travado = null;
      const { eixo, sentido, limite = 0.35 } = atual.current;
      const tamanho = eixo === "x" ? elemento.offsetWidth : elemento.offsetHeight;
      const primeira = amostras[0];
      const velocidade = primeira && event.timeStamp > primeira.t
        ? (deslocamento - primeira.v) / (event.timeStamp - primeira.t)
        : 0;
      const direcao = sentido === 0 ? Math.sign(deslocamento || velocidade) || 1 : sentido;
      const avancou = deslocamento * direcao;
      const dispensa = avancou > tamanho * limite || (velocidade * direcao > 0.5 && avancou > 12);
      if (!dispensa) {
        elemento.style.transition = "";
        elemento.style.transform = "";
        elemento.style.opacity = "";
        window.setTimeout(() => delete elemento.dataset.arrastando, 0);
        return;
      }
      const ate = direcao * (tamanho + 48);
      const restante = Math.abs(ate - deslocamento);
      const ms = Math.max(120, Math.min(320, restante / Math.max(Math.abs(velocidade), 1.2)));
      elemento.style.transition = `transform ${ms}ms cubic-bezier(0.2, 0.9, 0.2, 1), opacity ${ms}ms ease`;
      aplicar(ate);
      if (sentido === 0) {
        elemento.style.opacity = "0";
      }
      window.setTimeout(() => {
        atual.current.aoDispensar();
        window.requestAnimationFrame(soltarEstilo);
      }, ms);
    };

    const clique = (event: MouseEvent) => {
      if (elemento.dataset.arrastando !== undefined) {
        event.preventDefault();
        event.stopPropagation();
      }
    };

    elemento.addEventListener("pointerdown", baixo);
    elemento.addEventListener("pointermove", move);
    elemento.addEventListener("pointerup", cima);
    elemento.addEventListener("pointercancel", cima);
    elemento.addEventListener("click", clique, true);
    return () => {
      elemento.removeEventListener("pointerdown", baixo);
      elemento.removeEventListener("pointermove", move);
      elemento.removeEventListener("pointerup", cima);
      elemento.removeEventListener("pointercancel", cima);
      elemento.removeEventListener("click", clique, true);
    };
  }, [ref, opcoes.ativo]);
}

/** Verdadeiro quando o ponteiro principal é o dedo. */
export function useToque(): boolean {
  const consulta = "(pointer: coarse)";
  const [toque, setToque] = useState(() => window.matchMedia(consulta).matches);
  useEffect(() => {
    const midia = window.matchMedia(consulta);
    const mudar = () => setToque(midia.matches);
    midia.addEventListener("change", mudar);
    return () => midia.removeEventListener("change", mudar);
  }, []);
  return toque;
}

/**
 * A altura do teclado virtual, em --teclado no elemento. Uma folha presa ao fim
 * da tela usa esse valor para subir junto com o teclado.
 */
export function useTeclado(ref: RefObject<HTMLElement | null>, ativo: boolean) {
  useEffect(() => {
    const visivel = window.visualViewport;
    const elemento = ref.current;
    if (!ativo || !visivel || !elemento) {
      return;
    }
    const ajustar = () => {
      const teclado = Math.max(0, window.innerHeight - visivel.height - visivel.offsetTop);
      elemento.style.setProperty("--teclado", `${Math.round(teclado)}px`);
    };
    ajustar();
    visivel.addEventListener("resize", ajustar);
    visivel.addEventListener("scroll", ajustar);
    return () => {
      visivel.removeEventListener("resize", ajustar);
      visivel.removeEventListener("scroll", ajustar);
      elemento.style.removeProperty("--teclado");
    };
  }, [ref, ativo]);
}

/** Verdadeiro abaixo de 800 px, onde a lista vira gaveta e os painéis sobem de baixo. */
export function useEstreito(): boolean {
  const consulta = "(max-width: 800px)";
  const [estreito, setEstreito] = useState(() => window.matchMedia(consulta).matches);
  useEffect(() => {
    const midia = window.matchMedia(consulta);
    const mudar = () => setEstreito(midia.matches);
    midia.addEventListener("change", mudar);
    return () => midia.removeEventListener("change", mudar);
  }, []);
  return estreito;
}
