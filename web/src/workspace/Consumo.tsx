import { useEffect, useState } from "react";
import { lerConsumo, type Assinatura, type Consumo as Dados } from "../billing";
import { Esqueleto } from "../Skeleton";

const diaCurto = new Intl.DateTimeFormat("pt-BR", { day: "2-digit", month: "2-digit", timeZone: "UTC" });
const diaLongo = new Intl.DateTimeFormat("pt-BR", { day: "numeric", month: "long", timeZone: "UTC" });
const renovacao = new Intl.DateTimeFormat("pt-BR", { day: "numeric", month: "long", timeZone: "America/Sao_Paulo" });

/** O consumo do período no painel do plano: a franquia, o ritmo, os dias, as origens e, no escritório, as pessoas. */
export function Consumo({ assinatura }: { assinatura: Assinatura }) {
  const [dados, setDados] = useState<Dados | null | undefined>(undefined);
  const [falhou, setFalhou] = useState(false);

  useEffect(() => {
    let vivo = true;
    lerConsumo()
      .then((consumo) => vivo && setDados(consumo))
      .catch(() => vivo && setFalhou(true));
    return () => {
      vivo = false;
    };
  }, []);

  const usadas = dados?.usadas ?? assinatura.usadas;
  const limite = assinatura.ilimitado ? null : (dados?.mensagens ?? assinatura.mensagens);
  return (
    <section className="consumo" aria-labelledby="consumo-titulo">
      <div className="consumo-topo">
        <h3 id="consumo-titulo">Consumo</h3>
        {dados ? <small>{periodo(dados)}</small> : null}
      </div>
      {limite === null ? (
        <p className="consumo-numeros">
          <strong>{usadas}</strong> {usadas === 1 ? "mensagem" : "mensagens"} neste período, sem limite.
        </p>
      ) : (
        <Franquia usadas={usadas} limite={limite} />
      )}
      {limite !== null && usadas >= limite ? (
        <p className="consumo-aviso">A franquia deste período acabou. Ela volta na renovação.</p>
      ) : dados?.ritmo ? (
        <p className="consumo-ritmo">{ritmo(dados.ritmo)}</p>
      ) : null}
      {dados === undefined && !falhou ? (
        <div className="consumo-carregando" aria-hidden="true">
          <Esqueleto className="esqueleto-linha" />
        </div>
      ) : null}
      {falhou ? <p className="consumo-nota">Não foi possível ler o detalhe do consumo agora.</p> : null}
      {dados ? <Detalhe dados={dados} mcp={assinatura.mcp !== false} /> : null}
    </section>
  );
}

function Franquia({ usadas, limite }: { usadas: number; limite: number }) {
  const parte = limite > 0 ? Math.min(usadas / limite, 1) : 1;
  const nivel = parte >= 0.9 ? "alto" : parte >= 0.75 ? "medio" : "";
  return (
    <>
      <div
        className="consumo-barra"
        role="meter"
        aria-label="Mensagens usadas no período"
        aria-valuemin={0}
        aria-valuemax={limite}
        aria-valuenow={Math.min(usadas, limite)}
        aria-valuetext={`${usadas} de ${limite}`}
        data-nivel={nivel || undefined}
      >
        <span style={{ inlineSize: `${parte * 100}%` }} />
      </div>
      <p className="consumo-numeros">
        <strong>{usadas}</strong> de {limite} mensagens. {usadas >= limite ? "Não resta nenhuma." : `Restam ${limite - usadas}.`}
      </p>
    </>
  );
}

function Detalhe({ dados, mcp }: { dados: Dados; mcp: boolean }) {
  const antes = dados.usadas - dados.detalhadas;
  return (
    <>
      <Dias dias={dados.dias} mensal={dados.mensal} />
      {dados.mensal && antes > 0 ? (
        <p className="consumo-nota">
          {antes === 1 ? "Uma mensagem deste período veio" : `${antes} mensagens deste período vieram`} antes do detalhe por dia.
        </p>
      ) : null}
      {mcp || dados.origens.ia > 0 ? (
        <dl className="consumo-origens">
          <div>
            <dt>Na página</dt>
            <dd>{dados.origens.pagina}</dd>
          </div>
          <div>
            <dt>Por uma IA conectada</dt>
            <dd>{dados.origens.ia}</dd>
          </div>
        </dl>
      ) : null}
      {dados.escritorio?.papel === "titular" ? <Pessoas pessoas={dados.escritorio.pessoas} fora={dados.escritorio.fora} /> : null}
      {dados.escritorio?.papel === "membro" ? (
        <p className="consumo-nota">
          Você enviou {dados.escritorio.voce} das {dados.usadas} mensagens do escritório neste período.
        </p>
      ) : null}
    </>
  );
}

function Dias({ dias, mensal }: { dias: Dados["dias"]; mensal: boolean }) {
  const maior = Math.max(1, ...dias.map((dia) => dia.total));
  const comMensagem = dias.filter((dia) => dia.total > 0);
  const resumo = comMensagem.length
    ? comMensagem.map((dia) => `${diaCurto.format(new Date(dia.dia))}: ${dia.total}`).join(", ")
    : "nenhuma mensagem";
  if (dias.length < 2) {
    return null;
  }
  return (
    <figure className="consumo-grafico">
      <div className="consumo-dias" role="img" aria-label={`Mensagens por dia, ${mensal ? "neste período" : "nos últimos 30 dias"}: ${resumo}.`}>
        {dias.map((dia) => (
          <span
            key={dia.dia}
            title={`${diaCurto.format(new Date(dia.dia))}: ${dia.total} ${dia.total === 1 ? "mensagem" : "mensagens"}`}
            style={{ blockSize: dia.total ? `max(3px, ${(dia.total / maior) * 100}%)` : undefined }}
            data-vazio={dia.total ? undefined : ""}
          />
        ))}
      </div>
      <figcaption>
        <span>{diaCurto.format(new Date(dias[0].dia))}</span>
        <span>{mensal ? "Por dia" : "Últimos 30 dias"}</span>
        <span>Hoje</span>
      </figcaption>
    </figure>
  );
}

function Pessoas({ pessoas, fora }: { pessoas: { email: string; total: number; titular: boolean }[]; fora: number }) {
  const maior = Math.max(1, fora, ...pessoas.map((pessoa) => pessoa.total));
  const linhas = pessoas.map((pessoa) => ({ rotulo: pessoa.titular ? `${pessoa.email} (você)` : pessoa.email, total: pessoa.total }));
  if (fora > 0) {
    linhas.push({ rotulo: "Quem saiu do escritório", total: fora });
  }
  return (
    <ul className="consumo-pessoas" aria-label="Mensagens por pessoa">
      {linhas.map((linha) => (
        <li key={linha.rotulo}>
          <span>{linha.rotulo}</span>
          <strong>{linha.total}</strong>
          <i aria-hidden="true" style={{ inlineSize: `${(linha.total / maior) * 100}%` }} />
        </li>
      ))}
    </ul>
  );
}

function periodo(dados: Dados) {
  if (!dados.mensal) {
    return "Últimos 30 dias";
  }
  return `${diaLongo.format(new Date(dados.inicio))} a ${renovacao.format(new Date(dados.fim))}`;
}

function ritmo(atual: NonNullable<Dados["ritmo"]>) {
  const media = atual.porDia.toLocaleString("pt-BR", { maximumFractionDigits: 1 });
  if (atual.acabaEm) {
    return `No ritmo atual, cerca de ${media} por dia, a franquia acaba por volta de ${diaLongo.format(new Date(atual.acabaEm))}.`;
  }
  return `No ritmo atual, cerca de ${media} por dia, o período fecha com umas ${atual.previstas} mensagens.`;
}
