import { Retrato, Wordmark } from "./brand";
import { Rodape } from "./Documentos";
import { Icon } from "./icons";
import { ListaDePlanos, useAssinar, usePlanos } from "./Planos";
import { Esqueleto } from "./Skeleton";
import { BotaoTema } from "./modo";

export function Landing({
  dentro,
  carregandoConta,
  onEntrar,
  onAbrir,
}: {
  dentro: boolean;
  carregandoConta: boolean;
  onEntrar: () => void;
  onAbrir: (path: string) => void;
}) {
  const entrar = dentro ? "Abrir conversas" : "Começar";
  const { planos, prontos } = usePlanos();
  const { assinando, aviso, assinar } = useAssinar();

  function escolher(plano: string, usuarios: number) {
    if (!dentro) {
      onEntrar();
      return;
    }
    assinar(plano, usuarios);
  }

  return (
    <div className="inicio">
      <header className="topo">
        <div className="topo-miolo">
          <Wordmark />
          <nav>
            <a href="#planos">Planos</a>
            {carregandoConta ? (
              <Esqueleto className="esqueleto-botao" />
            ) : (
              <button type="button" className="acao" onClick={onEntrar}>
                {dentro ? "Abrir conversas" : "Entrar"}
                <Icon nome="seta" />
              </button>
            )}
            <BotaoTema />
          </nav>
        </div>
      </header>

      <main>
        <section className="hero">
          <div>
            <p className="olho">Jurisprudência de segundo grau</p>
            <h1>Peça o tema. A resposta cita a decisão.</h1>
            <p className="lead">
              Processo, data, ementa e o link do acórdão. A mensagem seguinte continua a busca.
            </p>
            <div className="chamadas">
              {carregandoConta ? (
                <Esqueleto className="esqueleto-botao" />
              ) : (
                <button type="button" className="acao" onClick={onEntrar}>
                  {entrar}
                  <Icon nome="seta" />
                </button>
              )}
              <a href="#como">Como funciona</a>
            </div>
          </div>
          <Example />
        </section>

        <section id="como" className="faixa">
          <h2>Como funciona</h2>
          <ol className="passos">
            <li>
              <Icon nome="documento" />
              <strong>O caso</strong>
              <span>Escreva, dite ou anexe a petição.</span>
            </li>
            <li>
              <Icon nome="busca" />
              <strong>A busca</strong>
              <span>A resposta traz o julgado e o link.</span>
            </li>
            <li>
              <Icon nome="mensagem" />
              <strong>O recorte</strong>
              <span>Peça um período, uma classe ou outro processo.</span>
            </li>
          </ol>
        </section>

        <section id="planos" className="faixa">
          <h2>Planos</h2>
          <ListaDePlanos
            planos={planos}
            prontos={prontos}
            assinando={assinando}
            aviso={aviso}
            onAssinar={escolher}
            onGratis={() => (dentro ? onAbrir("/app") : onEntrar())}
          />
        </section>

        <section className="faixa limite">
          <p>
            A leitura é do que o tribunal publicou. Não é parecer. Sem tribunal na frase, a busca é o TJSP. Outras cortes de segundo grau e os TRTs também entram.
          </p>
          {carregandoConta ? (
            <Esqueleto className="esqueleto-botao" />
          ) : (
            <button type="button" className="acao" onClick={onEntrar}>
              {entrar}
              <Icon nome="seta" />
            </button>
          )}
        </section>
      </main>

      <Rodape onAbrir={onAbrir} />
    </div>
  );
}

function Example() {
  return (
    <article className="amostra" aria-label="Exemplo de conversa">
      <p className="olho">Exemplo</p>
      <p className="eu">Erro médico oftalmológico em apelação cível.</p>
      <div className="fala">
        <Retrato nome />
        <div className="ficha">
          <p><strong>1015366-43.2020.8.26.0008</strong></p>
          <p>Apelação Cível · 2ª Câmara de Direito Privado · São Paulo</p>
          <p>Julgamento 23/01/2024 · Hertha Helena de Oliveira</p>
          <p>APELAÇÃO. ERRO MÉDICO.</p>
          <a href="https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=17751757&cdForo=0&casChecked=true">
            Abrir no e-SAJ
            <Icon nome="externo" />
          </a>
        </div>
      </div>
      <p className="eu">E os embargos desse processo?</p>
      <div className="fala">
        <Retrato nome />
        <div className="ficha">
          <p>Embargos de declaração no mesmo processo, julgamento 09/05/2024.</p>
          <a href="https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=17878323&cdForo=0&casChecked=true">
            Abrir no e-SAJ
            <Icon nome="externo" />
          </a>
        </div>
      </div>
    </article>
  );
}
