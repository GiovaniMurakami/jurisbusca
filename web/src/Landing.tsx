import { Plano } from "./billing";
import { Retrato, Wordmark } from "./brand";
import { Rodape } from "./Documentos";
import { Icon } from "./icons";
import { Esqueleto, EsqueletoPlano } from "./Skeleton";
import { BotaoTema } from "./modo";

export function Landing({
  dentro,
  carregandoConta,
  aviso,
  planos,
  planosProntos,
  assinando,
  onEntrar,
  onAbrir,
  onAssinar,
}: {
  dentro: boolean;
  carregandoConta: boolean;
  aviso: string;
  planos: Plano[];
  planosProntos: boolean;
  assinando: string;
  onEntrar: () => void;
  onAbrir: (path: string) => void;
  onAssinar: (plano: string) => void;
}) {
  const entrar = dentro ? "Abrir conversas" : "Começar";

  return (
    <div className="inicio">
      <header className="topo">
        <div className="topo-miolo">
          <Wordmark />
          <nav>
            <a href="#planos">Planos</a>
            <BotaoTema />
            {carregandoConta ? (
              <Esqueleto className="esqueleto-botao" />
            ) : (
              <button type="button" className="acao" onClick={onEntrar}>
                {dentro ? "Abrir conversas" : "Entrar"}
                <Icon nome="seta" />
              </button>
            )}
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
          <div className="planos-lista">
            {planosProntos ? null : <EsqueletoPlano />}
            {planosProntos ? planos.map((plano) => (
              <article className="plano" key={plano.id}>
                <p className="olho">{plano.nome}</p>
                <p className="preco">{plano.preco}<span>/{plano.intervalo}</span></p>
                <p>
                  {plano.ilimitado
                    ? "Mensagens ilimitadas."
                    : `${plano.mensagens} mensagens por mês.`}
                </p>
                {aviso ? <p className="erro">{aviso}</p> : null}
                <button type="button" className="acao" disabled={assinando === plano.id} aria-busy={assinando === plano.id} onClick={() => onAssinar(plano.id)}>
                  {assinando === plano.id ? (
                    <Esqueleto className="esqueleto-no-botao" />
                  ) : (
                    <>
                      Assinar
                      <Icon nome="seta" />
                    </>
                  )}
                </button>
              </article>
            )) : null}
          </div>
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
