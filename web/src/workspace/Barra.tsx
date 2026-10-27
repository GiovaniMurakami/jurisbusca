import { Atalho, ariaAtalho } from "../atalhos";
import { Icon } from "../icons";
import { BotaoTema } from "../modo";
import { Esqueleto } from "../Skeleton";
import { nomeTribunal, ramoTribunal, TRIBUNAIS, type CodigoTribunal, type Ramo } from "../tribunais";

/** O topo da conversa: gaveta, título, comandos, tema e a corte da próxima pergunta. */
export function Barra({
  menu,
  onMenu,
  abrindo,
  titulo,
  onComandos,
  tribunal,
  travado,
  onRamo,
  onTribunal,
}: {
  menu: boolean;
  onMenu: () => void;
  abrindo: boolean;
  titulo: string;
  onComandos: () => void;
  tribunal: CodigoTribunal;
  travado: boolean;
  onRamo: (ramo: Ramo) => void;
  onTribunal: (codigo: CodigoTribunal) => void;
}) {
  return (
    <header className="barra">
      <button type="button" className="texto menu" aria-label="Conversas" aria-expanded={menu} onClick={onMenu}>
        <Icon nome="menu" />
        <span>Conversas</span>
      </button>
      <h1>
        {abrindo ? (
          <>
            <span className="sr">Carregando a conversa</span>
            <Esqueleto className="esqueleto-titulo" />
          </>
        ) : (
          titulo
        )}
      </h1>
      <div className="barra-acoes">
        <button
          type="button"
          className="abrir-comandos"
          aria-label="Comandos"
          aria-keyshortcuts={ariaAtalho("mod+k")}
          aria-haspopup="dialog"
          onClick={onComandos}
        >
          <Icon nome="busca" />
          <span>Comandos</span>
          <Atalho combo="mod+k" />
        </button>
        <BotaoTema />
        <SeletorDeCorte tribunal={tribunal} travado={travado} onRamo={onRamo} onTribunal={onTribunal} />
      </div>
    </header>
  );
}

function SeletorDeCorte({
  tribunal,
  travado,
  onRamo,
  onTribunal,
}: {
  tribunal: CodigoTribunal;
  travado: boolean;
  onRamo: (ramo: Ramo) => void;
  onTribunal: (codigo: CodigoTribunal) => void;
}) {
  const ramo = ramoTribunal(tribunal);
  const doRamo = TRIBUNAIS.filter((item) => ramoTribunal(item.codigo) === ramo);
  const prontos = doRamo.filter((item) => item.pronto);
  const emBreve = doRamo.filter((item) => !item.pronto);
  return (
    <div className="seletor-corte">
      <div className="pilulas" role="tablist" aria-label="Ramo da justiça" data-selecao={ramo}>
        <button type="button" role="tab" aria-selected={ramo === "tj"} disabled={travado} onClick={() => onRamo("tj")}>
          TJ
        </button>
        <button type="button" role="tab" aria-selected={ramo === "trt"} disabled={travado} onClick={() => onRamo("trt")}>
          TRT
        </button>
      </div>
      <label className="tribunal">
        <span className="sr">Tribunal</span>
        <select
          aria-label="Tribunal"
          title={nomeTribunal(tribunal)}
          value={tribunal}
          disabled={travado}
          onChange={(event) => onTribunal(event.target.value as CodigoTribunal)}
        >
          <optgroup label="Disponíveis">
            {prontos.map((item) => (
              <option key={item.codigo} value={item.codigo}>
                {item.nome}
              </option>
            ))}
          </optgroup>
          {emBreve.length ? (
            <optgroup label="Em breve">
              {emBreve.map((item) => (
                <option key={item.codigo} value={item.codigo} disabled>
                  {item.nome} · em breve
                </option>
              ))}
            </optgroup>
          ) : null}
        </select>
      </label>
    </div>
  );
}
