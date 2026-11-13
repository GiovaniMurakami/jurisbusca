import { useCallback, useEffect, useState } from "react";
import { api, ApiError } from "../api";
import { Wordmark } from "../brand";
import { BotaoTema } from "../modo";
import { Barras, Colunas, Funil, type Ponto } from "./Graficos";

type Receita =
  | { erro: string }
  | { mrrCentavos: number; ativas: number; cancelamentoAgendado: number; canceladasNoPeriodo: number; porPlano: Record<string, number> };

type Resumo = {
  dias: number;
  inicio: string;
  fim: string;
  serie: Ponto[];
  canais: Record<string, number>;
  funil: { etapa: string; total: number }[];
  totais: { visitas: number; cliquesEntrar: number; cliquesPlanos: number; mensagens: number; contas: number; pagantes: number };
  origens: Record<string, number>;
  planos: Record<string, number>;
  receita: Receita;
  recentes: { email: string; criado: string; confirmado: boolean; plano: string }[];
};

const PERIODOS = [7, 30, 90];
const ORIGENS: Record<string, string> = { pagina: "Página", ia: "IA conectada" };

const reais = (centavos: number) => (centavos / 100).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });

function data(valor: string): string {
  const momento = new Date(valor);
  return Number.isNaN(momento.getTime()) ? "" : momento.toLocaleDateString("pt-BR", { day: "2-digit", month: "2-digit", year: "numeric" });
}

/** O painel do funil e dos acessos, só para quem administra o JurisBusca. */
export function Painel({ email, onLeave }: { email: string; onLeave: () => void }) {
  const [dias, setDias] = useState(30);
  const [resumo, setResumo] = useState<Resumo | null>(null);
  const [erro, setErro] = useState("");
  const [carregando, setCarregando] = useState(true);

  const carregar = useCallback((periodo: number) => {
    setCarregando(true);
    setErro("");
    api<Resumo>(`/painel?dias=${periodo}`)
      .then(setResumo)
      .catch((falha) => {
        if (falha instanceof ApiError && falha.status === 401) {
          onLeave();
          return;
        }
        setErro(falha instanceof Error ? falha.message : "Não foi possível ler o painel.");
      })
      .finally(() => setCarregando(false));
  }, [onLeave]);

  useEffect(() => {
    document.title = "Painel — JurisBusca";
    carregar(dias);
  }, [carregar, dias]);

  const receita = resumo && !("erro" in resumo.receita) ? resumo.receita : null;

  return (
    <div className="dash">
      <header className="dash-topo">
        <Wordmark />
        <span className="dash-titulo">Painel</span>
        <div className="dash-acoes">
          <div className="dash-periodo" role="group" aria-label="Período">
            {PERIODOS.map((periodo) => (
              <button key={periodo} type="button" aria-pressed={dias === periodo} onClick={() => setDias(periodo)}>
                {periodo} dias
              </button>
            ))}
          </div>
          <button type="button" className="dash-botao" onClick={() => carregar(dias)} disabled={carregando}>
            {carregando ? "Atualizando" : "Atualizar"}
          </button>
          <BotaoTema />
          <button type="button" className="dash-botao" onClick={onLeave} title={email}>
            Sair
          </button>
        </div>
      </header>

      <main className="dash-miolo" aria-busy={carregando}>
        {erro ? <p className="dash-erro" role="alert">{erro}</p> : null}
        {resumo ? (
          <>
            <p className="dash-intervalo">
              De {data(`${resumo.inicio}T12:00:00`)} a {data(`${resumo.fim}T12:00:00`)}. Os acessos contam só o site de produção.
            </p>

            <section className="dash-numeros" aria-label="Resumo">
              <Numero rotulo="Visitas à página inicial" valor={resumo.totais.visitas.toLocaleString("pt-BR")} />
              <Numero rotulo="Cadastros" valor={(resumo.funil[2]?.total ?? 0).toLocaleString("pt-BR")} />
              <Numero rotulo="Contas pagantes" valor={resumo.totais.pagantes.toLocaleString("pt-BR")} nota={`de ${resumo.totais.contas} contas`} />
              <Numero rotulo="Receita mensal (MRR)" valor={receita ? reais(receita.mrrCentavos) : "—"} nota={receita ? `${receita.ativas} assinaturas ativas` : "Stripe indisponível"} />
              <Numero rotulo="Mensagens" valor={resumo.totais.mensagens.toLocaleString("pt-BR")} />
            </section>

            <div className="dash-grade">
              <section className="dash-cartao dash-largo">
                <h2>Funil do período</h2>
                <Funil etapas={resumo.funil} />
              </section>

              <section className="dash-cartao dash-largo">
                <h2>Por dia</h2>
                <div className="dash-series">
                  <Colunas pontos={resumo.serie} campo="visita" rotulo="Visitas" />
                  <Colunas pontos={resumo.serie} campo="comecar" rotulo="Cliques em Começar" />
                  <Colunas pontos={resumo.serie} campo="cadastros" rotulo="Cadastros" />
                  <Colunas pontos={resumo.serie} campo="mensagens" rotulo="Mensagens" />
                </div>
              </section>

              <section className="dash-cartao">
                <h2>De onde vêm as visitas</h2>
                <Barras itens={resumo.canais} vazio="Nenhuma visita contada no período." />
                <p className="dash-nota">
                  Cliques em Entrar: {resumo.totais.cliquesEntrar.toLocaleString("pt-BR")} · em Planos: {resumo.totais.cliquesPlanos.toLocaleString("pt-BR")}
                </p>
              </section>

              <section className="dash-cartao">
                <h2>Contas por plano vigente</h2>
                <Barras itens={resumo.planos} vazio="Nenhuma conta." />
              </section>

              <section className="dash-cartao">
                <h2>Receita</h2>
                {receita ? (
                  <dl className="dash-lista">
                    <div><dt>MRR</dt><dd>{reais(receita.mrrCentavos)}</dd></div>
                    <div><dt>Assinaturas ativas</dt><dd>{receita.ativas}</dd></div>
                    <div><dt>Cancelamento agendado</dt><dd>{receita.cancelamentoAgendado}</dd></div>
                    <div><dt>Canceladas no período</dt><dd>{receita.canceladasNoPeriodo}</dd></div>
                  </dl>
                ) : (
                  <p className="dash-vazio">{"erro" in resumo.receita ? resumo.receita.erro : ""}</p>
                )}
                {receita ? <Barras itens={receita.porPlano} vazio="Nenhuma assinatura ativa." /> : null}
              </section>

              <section className="dash-cartao">
                <h2>Mensagens por origem</h2>
                <Barras
                  itens={Object.fromEntries(Object.entries(resumo.origens).map(([origem, total]) => [ORIGENS[origem] ?? origem, total]))}
                  vazio="Nenhuma mensagem no período."
                />
              </section>

              <section className="dash-cartao dash-largo">
                <h2>Cadastros recentes</h2>
                {resumo.recentes.length ? (
                  <table className="dash-tabela">
                    <thead>
                      <tr><th>E-mail</th><th>Criada em</th><th>E-mail confirmado</th><th>Plano</th></tr>
                    </thead>
                    <tbody>
                      {resumo.recentes.map((conta) => (
                        <tr key={conta.email}>
                          <td>{conta.email}</td>
                          <td>{data(conta.criado)}</td>
                          <td>{conta.confirmado ? "Sim" : "Não"}</td>
                          <td>{conta.plano}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                ) : (
                  <p className="dash-vazio">Nenhum cadastro no período.</p>
                )}
              </section>
            </div>
          </>
        ) : carregando ? (
          <p className="dash-vazio">Lendo o painel…</p>
        ) : null}
      </main>
    </div>
  );
}

function Numero({ rotulo, valor, nota }: { rotulo: string; valor: string; nota?: string }) {
  return (
    <div className="dash-numero">
      <span>{rotulo}</span>
      <strong>{valor}</strong>
      {nota ? <small>{nota}</small> : null}
    </div>
  );
}
