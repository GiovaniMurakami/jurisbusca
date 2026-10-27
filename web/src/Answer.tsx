import { memo, useMemo } from "react";
import { tribunalDaResposta } from "./citacao";
import {
  acoesDaResposta,
  paginaDaConsulta,
  partirResposta,
  podeVerMais,
  prepararResposta,
  termosDaConsulta,
  type RecortePedido,
} from "./formatAnswer";
import { Amostra } from "./resposta/Amostra";
import { BlocoDaDecisao } from "./resposta/Decisao";
import { comQuebras, semEmentaRepetida } from "./resposta/limpeza";
import { Trecho } from "./resposta/Trecho";

/** Memorizada: a conversa não é redesenhada a cada tecla digitada na pergunta. */
export const Answer = memo(function Answer({
  text,
  onRecorte,
}: {
  text: string;
  onRecorte?: (texto: string, recorte?: RecortePedido) => void;
}) {
  const preparado = useMemo(() => comQuebras(semEmentaRepetida(prepararResposta(text))), [text]);
  const partes = useMemo(() => partirResposta(preparado), [preparado]);
  const termos = useMemo(() => termosDaConsulta(preparado), [preparado]);
  const acoes = onRecorte ? acoesDaResposta(preparado) : [];
  const ampla = /a busca é ampla/i.test(preparado);
  const tribunal = tribunalDaResposta(preparado);
  const visiveis = ampla ? partes.decisoes.slice(0, 1) : partes.decisoes;
  const ocultas = ampla ? partes.decisoes.slice(1) : [];

  return (
    <article>
      {partes.antes ? <Trecho text={partes.antes} termos={termos} onRecorte={onRecorte} /> : null}
      {ampla && partes.depois ? <Trecho text={partes.depois} termos={termos} onRecorte={onRecorte} /> : null}
      {visiveis.map((decisao, index) => (
        <BlocoDaDecisao texto={decisao} termos={termos} tribunal={tribunal} key={`decisao-${index}`} />
      ))}
      {ocultas.length ? <Amostra ocultas={ocultas} termos={termos} tribunal={tribunal} /> : null}
      {!ampla && partes.depois ? <Trecho text={partes.depois} termos={termos} onRecorte={onRecorte} /> : null}
      {acoes.length ? (
        <p className="mais">
          {acoes.map((acao) => (
            <button type="button" key={acao.frase} onClick={() => onRecorte?.(acao.frase, acao.recorte)}>
              {acao.rotulo}
            </button>
          ))}
        </p>
      ) : null}
      {onRecorte && (partes.decisoes.length || podeVerMais(preparado)) ? (
        <p className="mais">
          {partes.decisoes.length ? (
            <button type="button" onClick={() => onRecorte("Repetir a consulta", { repetir: true })}>
              Repetir consulta
            </button>
          ) : null}
          {podeVerMais(preparado) ? (
            <button
              type="button"
              onClick={() => onRecorte("próxima página", { pagina: paginaDaConsulta(preparado) + 1 })}
            >
              Ver mais
            </button>
          ) : null}
        </p>
      ) : null}
    </article>
  );
});
