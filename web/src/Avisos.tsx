import { useCallback, useEffect, useRef, useState } from "react";
import { Atalho } from "./atalhos";
import { useArrastar } from "./gestos";
import { Icon } from "./icons";

export type Aviso = {
  id: number;
  texto: string;
  acao?: { rotulo: string; fazer: () => void };
  /** Chamado uma vez, quando o aviso sai sem a ação. */
  aoFechar?: () => void;
  duracao?: number;
  tom?: "erro";
};

type Novo = Omit<Aviso, "id">;

const SAIDA = 220;

export function useAvisos() {
  const [avisos, setAvisos] = useState<Array<Aviso & { saindo?: boolean }>>([]);
  const proximo = useRef(1);
  const resolvidos = useRef(new Set<number>());
  const lista = useRef(avisos);
  lista.current = avisos;

  const remover = useCallback((id: number, acionou: boolean) => {
    const aviso = lista.current.find((item) => item.id === id);
    if (!aviso || resolvidos.current.has(id)) {
      return;
    }
    resolvidos.current.add(id);
    if (acionou) {
      aviso.acao?.fazer();
    } else {
      aviso.aoFechar?.();
    }
    setAvisos((atual) => atual.map((item) => (item.id === id ? { ...item, saindo: true } : item)));
    window.setTimeout(() => {
      setAvisos((atual) => atual.filter((item) => item.id !== id));
      resolvidos.current.delete(id);
    }, SAIDA);
  }, []);

  const mostrar = useCallback((novo: Novo) => {
    const id = proximo.current;
    proximo.current += 1;
    const ativos = lista.current.filter((item) => !item.saindo);
    ativos.slice(0, Math.max(0, ativos.length - 3)).forEach((item) => remover(item.id, false));
    setAvisos((atual) => [...atual, { ...novo, id }]);
    return id;
  }, [remover]);

  /** A ação do aviso mais recente que tem uma. Devolve falso quando não há. */
  const desfazerUltimo = useCallback(() => {
    const ultimo = [...lista.current].reverse().find((item) => item.acao && !item.saindo);
    if (!ultimo) {
      return false;
    }
    remover(ultimo.id, true);
    return true;
  }, [remover]);

  /** Fecha todos sem a ação, como ao sair da página. */
  const encerrarTodos = useCallback(() => {
    lista.current.forEach((item) => remover(item.id, false));
  }, [remover]);

  return { avisos, mostrar, remover, desfazerUltimo, encerrarTodos };
}

export function PilhaDeAvisos({
  avisos,
  onRemover,
}: {
  avisos: Array<Aviso & { saindo?: boolean }>;
  onRemover: (id: number, acionou: boolean) => void;
}) {
  return (
    <ol className="avisos" aria-live="polite" aria-relevant="additions text">
      {avisos.map((aviso) => (
        <ItemAviso key={aviso.id} aviso={aviso} onRemover={onRemover} />
      ))}
    </ol>
  );
}

function ItemAviso({
  aviso,
  onRemover,
}: {
  aviso: Aviso & { saindo?: boolean };
  onRemover: (id: number, acionou: boolean) => void;
}) {
  const ref = useRef<HTMLLIElement>(null);
  const [visivel, setVisivel] = useState(false);
  const [parado, setParado] = useState(false);
  const restante = useRef(aviso.duracao ?? (aviso.acao ? 6000 : 4000));

  useEffect(() => {
    const quadro = window.requestAnimationFrame(() => setVisivel(true));
    return () => window.cancelAnimationFrame(quadro);
  }, []);

  useEffect(() => {
    if (parado || aviso.saindo) {
      return;
    }
    const inicio = performance.now();
    const timer = window.setTimeout(() => onRemover(aviso.id, false), restante.current);
    return () => {
      window.clearTimeout(timer);
      restante.current = Math.max(1200, restante.current - (performance.now() - inicio));
    };
  }, [parado, aviso.id, aviso.saindo, onRemover]);

  useArrastar(ref, {
    eixo: "x",
    sentido: 0,
    aoDispensar: () => onRemover(aviso.id, false),
    ativo: !aviso.saindo,
  });

  return (
    <li
      ref={ref}
      className={aviso.tom === "erro" ? "aviso erro" : "aviso"}
      data-estado={visivel && !aviso.saindo ? "aberto" : "fechado"}
      role={aviso.tom === "erro" ? "alert" : "status"}
      onPointerEnter={() => setParado(true)}
      onPointerLeave={() => setParado(false)}
      onFocus={() => setParado(true)}
      onBlur={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget as Node | null)) {
          setParado(false);
        }
      }}
    >
      <span className="aviso-texto">{aviso.texto}</span>
      {aviso.acao ? (
        <button type="button" className="aviso-acao" onClick={() => onRemover(aviso.id, true)}>
          {aviso.acao.rotulo}
          <Atalho combo="mod+z" />
        </button>
      ) : null}
      <button type="button" className="aviso-fechar" aria-label="Fechar aviso" onClick={() => onRemover(aviso.id, false)}>
        <Icon nome="fechar" />
      </button>
    </li>
  );
}
