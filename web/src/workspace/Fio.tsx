import { memo, type RefObject } from "react";
import { Andamento } from "../Andamento";
import { Answer } from "../Answer";
import type { Mensagem } from "../api";
import { Atalho } from "../atalhos";
import { Retrato } from "../brand";
import type { RecortePedido } from "../formatAnswer";
import { EsqueletoFio } from "../Skeleton";
import { nomeTribunal } from "../tribunais";
import { chaveDaMensagem, consultaEmAndamento } from "./apoio";

const EXEMPLOS = [
  { rotulo: "Danos morais em 2024", pergunta: "danos morais em 2024" },
  { rotulo: "Erro médico em janeiro de 2024", pergunta: "erro médico em janeiro de 2024" },
  { rotulo: "Um número de processo", pergunta: "1015366-43.2020.8.26.0008" },
];

/** As mensagens da conversa, a tela vazia com exemplos e a espera da resposta. Memorizado: digitar não redesenha o fio. */
export const Fio = memo(function Fio({
  avisoCopia,
  abrindo,
  mensagens,
  destaque,
  onRecorte,
  onExemplo,
  enviando,
  emEnvio,
  tribunal,
  onCancelar,
  fimRef,
}: {
  avisoCopia: string;
  abrindo: boolean;
  mensagens: Mensagem[];
  destaque: string;
  onRecorte: (texto: string, pedido?: RecortePedido) => void;
  onExemplo: (pergunta: string) => void;
  enviando: boolean;
  emEnvio: { conversa: string; envio: string } | null;
  tribunal: string;
  onCancelar: () => void;
  fimRef: RefObject<HTMLDivElement | null>;
}) {
  return (
    <div className="fio">
      {avisoCopia ? (
        <p className="copia-aviso" role="status">
          {avisoCopia}
        </p>
      ) : null}
      {abrindo ? (
        <EsqueletoFio rotulo="Carregando a conversa" />
      ) : mensagens.length ? (
        mensagens.map((mensagem, index) => {
          const id = mensagem.quando === "agora" ? "pendente" : chaveDaMensagem(index);
          const chega = id === destaque ? " chega" : "";
          return mensagem.papel === "user" ? (
            <p className={`eu${chega}`} key={id}>
              <span className="sr">Você</span>
              {mensagem.tribunal ? <small>{nomeTribunal(mensagem.tribunal)}</small> : null}
              {mensagem.texto}
              {mensagem.anexo ? <small>Arquivo anexado</small> : null}
            </p>
          ) : (
            <div className={`fala${chega}`} key={id}>
              <Retrato />
              <div className="resposta">
                <span className="sr">JurisBusca</span>
                <Answer text={mensagem.texto} onRecorte={onRecorte} />
              </div>
            </div>
          );
        })
      ) : (
        <div className="vazio">
          <Retrato grande nome />
          <h2>O que o tribunal já decidiu?</h2>
          <p>
            Um tema e um período, como danos morais em 2024, já consultam o tribunal.
            Sem período, o filtro é confirmado antes da busca.
          </p>
          <div className="exemplos">
            {EXEMPLOS.map((exemplo) => (
              <button key={exemplo.pergunta} type="button" onClick={() => onExemplo(exemplo.pergunta)}>
                {exemplo.rotulo}
              </button>
            ))}
          </div>
          <p className="dica-comandos" aria-hidden="true">
            <Atalho combo="mod+k" /> abre os comandos. <Atalho combo="/" /> vai para a pergunta.
          </p>
        </div>
      )}
      {enviando && emEnvio ? (
        <Andamento
          key={emEnvio.envio}
          conversa={emEnvio.conversa}
          envio={emEnvio.envio}
          tribunal={tribunal}
          onCancelar={onCancelar}
        />
      ) : enviando ? (
        <div className="fala">
          <Retrato girando />
          <p className="espera" role="status">
            <span className="pontos" aria-hidden="true"><i /><i /><i /></span>
            {consultaEmAndamento(tribunal)}
          </p>
        </div>
      ) : null}
      <div ref={fimRef} />
    </div>
  );
});
