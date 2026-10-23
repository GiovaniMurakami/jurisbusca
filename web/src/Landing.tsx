import { Wordmark } from "./brand";

export function Landing({
  dentro,
  onEntrar,
}: {
  dentro: boolean;
  onEntrar: () => void;
}) {
  const entrar = dentro ? "Abrir conversas" : "Começar";

  return (
    <div className="inicio">
      <header className="topo">
        <Wordmark />
        <nav>
          <button type="button" className="texto" onClick={onEntrar}>
            {dentro ? "Abrir conversas" : "Entrar"}
          </button>
          {dentro ? null : (
            <button type="button" className="acao" onClick={onEntrar}>
              Começar
            </button>
          )}
        </nav>
      </header>

      <main>
        <section className="hero">
          <div>
            <p className="olho">Assistente para o advogado</p>
            <h1>Um assessor que consulta o TJSP e permanece na conversa.</h1>
            <p className="lead">
              Descreva o caso ou anexe a petição. O agente busca os julgados de segundo grau
              publicados no e-SAJ, cita processo, classe, órgão, data e ementa com o link do
              acórdão, e a mensagem seguinte continua no mesmo fio.
            </p>
            <div className="chamadas">
              <button type="button" className="acao" onClick={onEntrar}>
                {entrar}
              </button>
              <a href="#como">Como o agente trabalha</a>
            </div>
          </div>
          <Example />
        </section>

        <section id="como" className="faixa">
          <h2>O agente faz a pesquisa. Você conduz o recorte.</h2>
          <ol className="passos">
            <li>
              <strong>O caso</strong>
              <span>Escreva o tema em linguagem comum ou anexe a petição em PDF ou texto.</span>
            </li>
            <li>
              <strong>A consulta</strong>
              <span>O agente formula os termos, pesquisa o e-SAJ e separa as ementas que respondem ao tema.</span>
            </li>
            <li>
              <strong>O fio</strong>
              <span>Peça um período, uma classe ou um processo. O histórico fica na sua conta.</span>
            </li>
          </ol>
        </section>

        <section className="faixa grade">
          <article>
            <h2>Citação verificável</h2>
            <p>Cada julgado volta com processo, classe, órgão julgador, data, ementa e o link direto do e-SAJ.</p>
          </article>
          <article>
            <h2>A conversa continua</h2>
            <p>A próxima mensagem segue o que já foi encontrado. Nova conversa abre outro fio de pesquisa.</p>
          </article>
          <article>
            <h2>Feito para a banca</h2>
            <p>A conta guarda o histórico. A sessão fica num cookie HTTP-only, fora do alcance da página.</p>
          </article>
        </section>

        <section className="faixa limite">
          <p>
            Pesquisa dos julgados de segundo grau publicados pelo Tribunal de Justiça de São Paulo.
            A leitura é da ementa, uma página por vez. O texto acompanha a fonte e não substitui o acórdão nem um parecer.
          </p>
          <button type="button" className="acao" onClick={onEntrar}>
            {entrar}
          </button>
        </section>
      </main>

      <footer className="rodape">
        <Wordmark />
        <p>Jurisprudência de segundo grau do TJSP</p>
      </footer>
    </div>
  );
}

function Example() {
  return (
    <article className="amostra" aria-label="Exemplo de conversa">
      <p className="olho">Exemplo</p>
      <p className="eu">Erro médico oftalmológico em apelação cível.</p>
      <div className="ficha">
        <p><strong>1015366-43.2020.8.26.0008</strong></p>
        <p>Apelação Cível · 2ª Câmara de Direito Privado · São Paulo</p>
        <p>Julgamento 23/01/2024 · Hertha Helena de Oliveira</p>
        <p>APELAÇÃO. ERRO MÉDICO.</p>
        <a href="https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=17751757&cdForo=0&casChecked=true">Abrir no e-SAJ</a>
      </div>
      <p className="eu">E os embargos desse processo?</p>
      <div className="ficha">
        <p>Embargos de declaração no mesmo processo, julgamento 09/05/2024.</p>
        <a href="https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=17878323&cdForo=0&casChecked=true">Abrir no e-SAJ</a>
      </div>
    </article>
  );
}
