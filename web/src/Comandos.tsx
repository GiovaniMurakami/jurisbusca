import { KeyboardEvent, PointerEvent, ReactNode, useEffect, useMemo, useRef, useState } from "react";
import { Atalho, Kbd, ariaAtalho } from "./atalhos";
import { useArrastar, useEstreito, useFechar, usePresenca, useTeclado, useToque } from "./gestos";
import { Icon } from "./icons";

type NomeIcone = Parameters<typeof Icon>[0]["nome"];

export type Comando = {
  id: string;
  rotulo: string;
  grupo: string;
  icone?: NomeIcone;
  atalho?: string;
  /** Outras palavras que a busca encontra. */
  palavras?: string;
  marcado?: boolean;
  fazer?: () => void;
  sub?: Comando[];
};

type Ponto = { x: number; y: number };

/** Tempo que o submenu espera enquanto o ponteiro atravessa outras linhas a caminho dele. */
const ESPERA_TRIANGULO = 320;

function dobrar(texto: string): string {
  return texto.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
}

function encontra(comando: Comando, termos: string[]): boolean {
  const alvo = dobrar(`${comando.rotulo} ${comando.grupo} ${comando.palavras ?? ""}`);
  return termos.every((termo) => alvo.includes(termo));
}

/** O ponto está no triângulo abc. */
function dentroDoTriangulo(p: Ponto, a: Ponto, b: Ponto, c: Ponto): boolean {
  const lado = (p1: Ponto, p2: Ponto, p3: Ponto) => (p1.x - p3.x) * (p2.y - p3.y) - (p2.x - p3.x) * (p1.y - p3.y);
  const d1 = lado(p, a, b);
  const d2 = lado(p, b, c);
  const d3 = lado(p, c, a);
  const negativo = d1 < 0 || d2 < 0 || d3 < 0;
  const positivo = d1 > 0 || d2 > 0 || d3 > 0;
  return !(negativo && positivo);
}

export function MenuDeComandos({
  aberto,
  comandos,
  onFechar,
}: {
  aberto: boolean;
  comandos: Comando[];
  onFechar: () => void;
}) {
  const { montado, estado } = usePresenca(aberto, 220);
  useFechar(aberto, onFechar);
  if (!montado) {
    return null;
  }
  return <Painel estado={estado} comandos={comandos} onFechar={onFechar} />;
}

function Painel({
  estado,
  comandos,
  onFechar,
}: {
  estado: "aberto" | "fechado";
  comandos: Comando[];
  onFechar: () => void;
}) {
  const estreito = useEstreito();
  const toque = useToque();
  // No toque, nenhuma linha começa destacada: o destaque é do teclado.
  const inicial = toque ? -1 : 0;
  const [busca, setBusca] = useState("");
  const [ativo, setAtivo] = useState(inicial);
  const [subAberto, setSubAberto] = useState<string | null>(null);
  const [subAtivo, setSubAtivo] = useState(-1);
  const [dentroDoSub, setDentroDoSub] = useState(false);
  const fundoRef = useRef<HTMLDivElement>(null);
  const painelRef = useRef<HTMLDivElement>(null);
  const listaRef = useRef<HTMLUListElement>(null);
  const subRef = useRef<HTMLUListElement>(null);
  const entradaRef = useRef<HTMLInputElement>(null);
  const rastro = useRef<Ponto[]>([]);
  const adiado = useRef(0);

  useArrastar(painelRef, { eixo: "y", sentido: 1, aoDispensar: onFechar, alca: ".comandos-alca", ativo: estreito });
  useTeclado(fundoRef, estreito);

  useEffect(() => {
    // No celular o teclado só sobe quando a pessoa toca na busca.
    if (toque) {
      painelRef.current?.focus({ preventScroll: true });
    } else {
      entradaRef.current?.focus();
    }
    return () => window.clearTimeout(adiado.current);
  }, []);

  const visiveis = useMemo(() => {
    const termos = dobrar(busca).split(/\s+/).filter(Boolean);
    if (!termos.length) {
      return comandos;
    }
    const achados: Comando[] = [];
    for (const comando of comandos) {
      if (comando.sub) {
        for (const filho of comando.sub) {
          if (encontra(filho, termos) || encontra({ ...filho, palavras: `${filho.palavras ?? ""} ${comando.rotulo}` }, termos)) {
            achados.push({ ...filho, grupo: comando.rotulo });
          }
        }
        continue;
      }
      if (encontra(comando, termos)) {
        achados.push(comando);
      }
    }
    return achados;
  }, [busca, comandos]);

  const drill = estreito && subAberto !== null;
  const pai = subAberto !== null ? comandos.find((comando) => comando.id === subAberto) : undefined;
  const titulo = pai ? pai.rotulo.split(" · ")[0] : "";
  const filhos = useMemo(() => {
    const todos = pai?.sub ?? [];
    const termos = dobrar(busca).split(/\s+/).filter(Boolean);
    return drill && termos.length ? todos.filter((filho) => encontra(filho, termos)) : todos;
  }, [pai, busca, drill]);
  const variosGrupos = new Set(filhos.map((filho) => filho.grupo)).size > 1;

  useEffect(() => {
    // Dentro do submenu no celular, a busca filtra o submenu e não o fecha.
    if (drill) {
      setSubAtivo(inicial);
      return;
    }
    setAtivo(inicial);
    setSubAberto(null);
    setDentroDoSub(false);
  }, [busca]);

  useEffect(() => {
    const lista = drill ? subRef.current : listaRef.current;
    const indice = drill || dentroDoSub ? subAtivo : ativo;
    const alvo = (dentroDoSub ? subRef.current : lista)?.querySelectorAll<HTMLElement>("[role=option]")[indice];
    alvo?.scrollIntoView({ block: "nearest" });
  }, [ativo, subAtivo, drill, dentroDoSub]);

  function executar(comando: Comando, viaTeclado = !toque) {
    if (comando.sub) {
      abrirSub(comando, viaTeclado);
      return;
    }
    onFechar();
    window.setTimeout(() => comando.fazer?.(), 0);
  }

  function abrirSub(comando: Comando, comTeclado: boolean) {
    if (estreito && busca) {
      setBusca("");
    }
    setSubAberto(comando.id);
    const marcado = comando.sub?.findIndex((filho) => filho.marcado) ?? -1;
    setSubAtivo(comTeclado ? Math.max(0, marcado) : -1);
    setDentroDoSub(comTeclado);
  }

  function fecharSub() {
    setSubAberto(null);
    setSubAtivo(-1);
    setDentroDoSub(false);
  }

  function ativarLinha(indice: number) {
    window.clearTimeout(adiado.current);
    setAtivo(indice);
    setDentroDoSub(false);
    const comando = visiveis[indice];
    if (!estreito && comando?.sub) {
      abrirSub(comando, false);
    } else if (!estreito) {
      fecharSub();
    }
  }

  function aoMoverNaLinha(indice: number, event: PointerEvent) {
    if (event.pointerType !== "mouse") {
      return;
    }
    const ponto = { x: event.clientX, y: event.clientY };
    rastro.current = [...rastro.current.slice(-3), ponto];
    if (indice === ativo && !dentroDoSub) {
      window.clearTimeout(adiado.current);
      return;
    }
    const sub = subRef.current;
    const origem = rastro.current[0];
    if (sub && subAberto !== null && origem && origem !== ponto) {
      const caixa = sub.getBoundingClientRect();
      const borda = caixa.left >= origem.x ? caixa.left : caixa.right;
      const a = origem;
      const b = { x: borda, y: caixa.top - 6 };
      const c = { x: borda, y: caixa.bottom + 6 };
      if (dentroDoTriangulo(ponto, a, b, c)) {
        window.clearTimeout(adiado.current);
        adiado.current = window.setTimeout(() => ativarLinha(indice), ESPERA_TRIANGULO);
        return;
      }
    }
    ativarLinha(indice);
  }

  function teclar(event: KeyboardEvent<HTMLInputElement>) {
    const emSub = drill || dentroDoSub;
    const total = emSub ? filhos.length : visiveis.length;
    const mover = (passo: number) => {
      if (!total) {
        return;
      }
      const seguinte = (atual: number) => (atual < 0 ? (passo > 0 ? 0 : total - 1) : (atual + passo + total) % total);
      if (emSub) {
        setSubAtivo(seguinte);
      } else {
        setAtivo(seguinte);
        if (!estreito) {
          fecharSub();
        }
      }
    };
    switch (event.key) {
      case "ArrowDown":
        event.preventDefault();
        mover(1);
        return;
      case "ArrowUp":
        event.preventDefault();
        mover(-1);
        return;
      case "Home":
      case "End":
        if (!busca) {
          event.preventDefault();
          const ponta = event.key === "Home" ? 0 : total - 1;
          if (emSub) {
            setSubAtivo(ponta);
          } else {
            setAtivo(ponta);
          }
        }
        return;
      case "ArrowRight": {
        const comando = visiveis[ativo];
        if (!emSub && comando?.sub && entradaRef.current?.selectionStart === busca.length) {
          event.preventDefault();
          abrirSub(comando, true);
        }
        return;
      }
      case "ArrowLeft":
        if (emSub && entradaRef.current?.selectionStart === 0) {
          event.preventDefault();
          fecharSub();
        }
        return;
      case "Enter": {
        event.preventDefault();
        const comando = emSub ? filhos[subAtivo] : visiveis[ativo];
        if (comando) {
          executar(comando, true);
        }
        return;
      }
      case "Escape":
        if (emSub) {
          event.preventDefault();
          event.stopPropagation();
          fecharSub();
        }
        return;
      case "Backspace":
        if (drill && !busca) {
          event.preventDefault();
          fecharSub();
        }
        return;
      default:
    }
  }

  const ativoId = drill || dentroDoSub
    ? subAtivo >= 0 && filhos[subAtivo] ? `comando-${filhos[subAtivo].id}` : undefined
    : visiveis[ativo] ? `comando-${visiveis[ativo].id}` : undefined;

  return (
    <div ref={fundoRef} className="comandos-fundo" data-estado={estado} role="presentation" onClick={onFechar}>
      <div
        ref={painelRef}
        className="comandos"
        role="dialog"
        aria-modal="true"
        aria-label="Comandos"
        tabIndex={-1}
        data-estado={estado}
        onClick={(event) => event.stopPropagation()}
      >
        <div className="comandos-alca" aria-hidden="true" />
        <div className="comandos-busca">
          <Icon nome="busca" />
          <input
            ref={entradaRef}
            value={busca}
            onChange={(event) => setBusca(event.target.value)}
            onKeyDown={teclar}
            placeholder={drill && pai ? `Buscar em ${titulo}` : "Buscar um comando ou uma conversa"}
            enterKeyHint="go"
            role="combobox"
            aria-expanded="true"
            aria-controls={drill ? "comandos-sub" : "comandos-lista"}
            aria-activedescendant={ativoId}
            aria-autocomplete="list"
            autoComplete="off"
            spellCheck={false}
          />
          <Atalho combo="esc" className="comandos-esc" />
        </div>
        {drill && pai ? (
          <>
            <button type="button" className="comandos-voltar" onClick={fecharSub}>
              <Icon nome="esquerda" />
              {titulo}
            </button>
            <ul id="comandos-sub" ref={subRef} className="comandos-lista" role="listbox" aria-label={titulo}>
              {filhos.length === 0 ? <li className="comandos-vazio">Nada com esse nome.</li> : null}
              {filhos.map((filho, indice) => (
                <Grupo key={filho.id} anterior={filhos[indice - 1]} comando={filho} mostrar={variosGrupos}>
                  <Linha
                    comando={filho}
                    ativo={indice === subAtivo}
                    onAtivar={() => setSubAtivo(indice)}
                    onExecutar={() => executar(filho)}
                  />
                </Grupo>
              ))}
            </ul>
          </>
        ) : (
          <div className="comandos-corpo">
            <ul
              id="comandos-lista"
              ref={listaRef}
              className="comandos-lista"
              role="listbox"
              aria-label="Comandos"
              onPointerLeave={() => window.clearTimeout(adiado.current)}
            >
              {visiveis.length === 0 ? <li className="comandos-vazio">Nenhum comando com esse nome.</li> : null}
              {visiveis.map((comando, indice) => (
                <Grupo key={comando.id} anterior={visiveis[indice - 1]} comando={comando}>
                  <Linha
                    comando={comando}
                    ativo={indice === ativo && !dentroDoSub}
                    aberto={subAberto === comando.id}
                    onMover={(event) => aoMoverNaLinha(indice, event)}
                    onAtivar={() => ativarLinha(indice)}
                    onExecutar={() => {
                      setAtivo(indice);
                      executar(comando);
                    }}
                  />
                </Grupo>
              ))}
            </ul>
            {pai && !estreito ? (
              <ul
                id="comandos-sub"
                ref={subRef}
                className="comandos-sub"
                role="listbox"
                aria-label={pai.rotulo}
                style={posicaoDoSub(listaRef.current, visiveis.indexOf(pai))}
                onPointerEnter={() => window.clearTimeout(adiado.current)}
              >
                {filhos.map((filho, indice) => (
                  <Grupo key={filho.id} anterior={filhos[indice - 1]} comando={filho} mostrar={variosGrupos}>
                    <Linha
                      comando={filho}
                      ativo={indice === subAtivo}
                      onAtivar={() => {
                        setSubAtivo(indice);
                        setDentroDoSub(true);
                      }}
                      onExecutar={() => executar(filho)}
                    />
                  </Grupo>
                ))}
              </ul>
            ) : null}
          </div>
        )}
        <footer className="comandos-rodape" aria-hidden="true">
          <span><Kbd keys={["↑", "↓"]} /> navegar</span>
          <span><Kbd keys={["↵"]} /> abrir</span>
          <span><Kbd keys={["→"]} /> opções</span>
          <span><Kbd keys={["Esc"]} /> fechar</span>
        </footer>
      </div>
    </div>
  );
}

/** O submenu sai à direita do painel. Sem espaço na janela, cobre a borda direita da lista. */
function posicaoDoSub(lista: HTMLUListElement | null, indice: number) {
  const linha = lista?.querySelectorAll<HTMLElement>("[role=option]")[indice];
  if (!lista || !linha) {
    return undefined;
  }
  const top = Math.max(0, linha.offsetTop - lista.scrollTop - 6);
  const cabe = lista.getBoundingClientRect().right + 8 + 260 <= window.innerWidth - 8;
  return cabe ? { top, left: "calc(100% + 8px)" } : { top, right: 8 };
}

function Grupo({
  anterior,
  comando,
  mostrar = true,
  children,
}: {
  anterior?: Comando;
  comando: Comando;
  mostrar?: boolean;
  children: ReactNode;
}) {
  return (
    <>
      {mostrar && anterior?.grupo !== comando.grupo ? (
        <li className="comandos-grupo" role="presentation">
          {comando.grupo}
        </li>
      ) : null}
      {children}
    </>
  );
}

function Linha({
  comando,
  ativo,
  aberto = false,
  onMover,
  onAtivar,
  onExecutar,
}: {
  comando: Comando;
  ativo: boolean;
  aberto?: boolean;
  onMover?: (event: PointerEvent) => void;
  onAtivar: () => void;
  onExecutar: () => void;
}) {
  return (
    <li
      id={`comando-${comando.id}`}
      className={`comando${ativo ? " ativo" : ""}${aberto ? " aberto" : ""}`}
      role="option"
      aria-selected={ativo}
      aria-checked={comando.marcado === undefined ? undefined : comando.marcado}
      aria-keyshortcuts={comando.atalho ? ariaAtalho(comando.atalho) : undefined}
      onPointerMove={onMover ?? ((event) => event.pointerType === "mouse" && !ativo && onAtivar())}
      onClick={onExecutar}
    >
      {comando.icone ? <Icon nome={comando.icone} /> : <span className="comando-vazio" aria-hidden="true" />}
      <span className="comando-rotulo">{comando.rotulo}</span>
      {comando.marcado ? <Icon nome="check" /> : null}
      {comando.atalho ? <Atalho combo={comando.atalho} /> : null}
      {comando.sub ? <Icon nome="direita" /> : null}
    </li>
  );
}
