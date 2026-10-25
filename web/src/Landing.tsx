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
            <p className="olho">Assistente para o advogado</p>
            <h1>JurisBusca consulta os tribunais e permanece na conversa.</h1>
            <p className="lead">
              Descreva o caso, dite ou anexe a petição. O agente busca os julgados de segundo grau,
              cita processo, classe, órgão, data e ementa com o link da decisão, e a mensagem seguinte
              continua no mesmo fio. O seletor separa os tribunais de justiça e os regionais do
              trabalho. A leitura automática cobre o e-SAJ, a Bahia, o Distrito Federal, o Espírito
              Santo, o Pará, Santa Catarina e os TRTs da 1ª à 24ª Região. Nas outras cortes a
              resposta explica o limite da página pública.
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
              <a href="#como">Como o agente trabalha</a>
            </div>
          </div>
          <Example />
        </section>

        <section id="como" className="faixa">
          <h2>O agente faz a pesquisa. Você conduz o recorte.</h2>
          <ol className="passos">
            <li>
              <Icon nome="documento" />
              <strong>O caso</strong>
              <span>Escreva, dite ou anexe a petição em PDF ou texto.</span>
            </li>
            <li>
              <Icon nome="busca" />
              <strong>A consulta</strong>
              <span>O agente formula os termos, pesquisa o tribunal e separa as ementas que respondem ao tema.</span>
            </li>
            <li>
              <Icon nome="mensagem" />
              <strong>O fio</strong>
              <span>Peça um período, uma classe ou um processo. O histórico fica na sua conta.</span>
            </li>
          </ol>
        </section>

        <section className="faixa grade">
          <article>
            <Icon nome="externo" />
            <h2>Citação verificável</h2>
            <p>Cada julgado volta com processo, classe, órgão julgador, data, ementa e o link da decisão.</p>
          </article>
          <article>
            <Icon nome="mensagem" />
            <h2>A conversa continua</h2>
            <p>A próxima mensagem segue o que já foi encontrado. Nova conversa abre outro fio de pesquisa.</p>
          </article>
          <article>
            <Icon nome="cadeado" />
            <h2>Feito para a banca</h2>
            <p>A conta guarda o histórico. A sessão fica num cookie HTTP-only, fora do alcance da página.</p>
          </article>
        </section>

        <section id="planos" className="faixa">
          <h2>Planos por quantidade de mensagens.</h2>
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
                  {" "}O pagamento é feito no Stripe.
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
            Pesquisa dos julgados de segundo grau. O e-SAJ, a Bahia, o Distrito Federal, o Espírito Santo, o Pará, Santa Catarina e os TRTs da 1ª à 24ª Região têm leitura automática.
            A leitura é da ementa, uma página por vez. O texto acompanha a fonte e não substitui o acórdão nem um parecer.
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
