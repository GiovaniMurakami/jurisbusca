import { useEffect } from "react";
import type { FormEvent, RefObject } from "react";
import { Atalho } from "../atalhos";
import type { Assinatura } from "../billing";
import { Icon } from "../icons";
import { Esqueleto } from "../Skeleton";
import { podeRepetir } from "./apoio";
import type { Anexo } from "./useAnexo";

/** Sem `field-sizing`, a caixa cresce pela altura do texto; com ele, o CSS faz isso. */
const CRESCE_PELO_CSS = typeof CSS !== "undefined" && CSS.supports("field-sizing", "content");

/** A caixa da pergunta, o ditado, o anexo e o Enviar. */
export function Compositor({
  assinatura,
  erro,
  onRepetir,
  pergunta,
  onPergunta,
  perguntaRef,
  enviando,
  ouvindo,
  onDitar,
  anexo,
  semPeticao,
  onEnviar,
}: {
  assinatura: Assinatura | null | undefined;
  erro: string;
  onRepetir: () => void;
  pergunta: string;
  onPergunta: (texto: string) => void;
  perguntaRef: RefObject<HTMLTextAreaElement | null>;
  enviando: boolean;
  ouvindo: boolean;
  onDitar: () => void;
  anexo: Anexo;
  semPeticao: boolean;
  onEnviar: (event: FormEvent) => void;
}) {
  useEffect(() => {
    const campo = perguntaRef.current;
    if (!campo || CRESCE_PELO_CSS) {
      return;
    }
    campo.style.height = "auto";
    campo.style.height = `${Math.min(campo.scrollHeight + 2, window.innerHeight * 0.4)}px`;
  }, [pergunta, perguntaRef]);
  const ocupado = enviando || anexo.extraindo;
  const podeEnviar = pergunta.trim().length > 0 || anexo.documento.length > 0;
  return (
    <form className="compositor" onSubmit={onEnviar}>
      {assinatura === undefined ? (
        <div className="aviso-plano" role="status">
          <span className="sr">Carregando o plano</span>
          <Esqueleto className="esqueleto-linha" />
          <Esqueleto className="esqueleto-botao" />
        </div>
      ) : assinatura === null ? (
        <div className="aviso-plano">
          <p>Assine um plano para enviar mensagens.</p>
        </div>
      ) : null}
      {erro ? (
        <p className="erro" id="erro-envio" role="alert">
          {erro}
          {podeRepetir(erro) ? (
            <button type="button" onClick={onRepetir}>
              Tentar de novo
            </button>
          ) : null}
        </p>
      ) : null}
      <label className="sr" htmlFor="pergunta">Pergunta</label>
      <textarea
        id="pergunta"
        ref={perguntaRef}
        value={pergunta}
        onChange={(event) => onPergunta(event.target.value)}
        onKeyDown={(event) => {
          if (event.key === "Enter" && !event.shiftKey) {
            event.preventDefault();
            event.currentTarget.form?.requestSubmit();
          }
        }}
        disabled={enviando}
        placeholder="Tema e período: danos morais em 2024"
        aria-invalid={erro ? true : undefined}
        aria-errormessage={erro ? "erro-envio" : undefined}
        aria-keyshortcuts="/"
        rows={2}
        maxLength={2000}
      />
      {ouvindo ? <p className="ouvindo" role="status">Ouvindo… fale a pergunta</p> : null}
      <div className="acoes">
        <div className="ferramentas">
          <button
            type="button"
            className={ouvindo ? "microfone ativo" : "microfone"}
            aria-pressed={ouvindo}
            disabled={enviando}
            onClick={onDitar}
          >
            <Icon nome="microfone" />
            <span className="rotulo-curto">{ouvindo ? "Ouvindo" : "Ditar"}</span>
          </button>
          <label
            className={semPeticao ? "anexo desligado" : "anexo"}
            htmlFor="arquivo"
            title={semPeticao ? "O plano Entrada não inclui anexar petição. O Profissional e o Escritório incluem." : undefined}
          >
            <Icon nome="clipe" />
            {anexo.extraindo ? (
              <>
                <span className="sr">Lendo o arquivo</span>
                <Esqueleto className="esqueleto-linha curta" />
              </>
            ) : (
              anexo.arquivo || "Anexar"
            )}
          </label>
          <input
            ref={anexo.arquivoRef}
            id="arquivo"
            type="file"
            accept=".pdf,.txt,application/pdf,text/plain"
            disabled={semPeticao}
            onChange={anexo.onFile}
          />
        </div>
        <button type="submit" disabled={ocupado || !podeEnviar} aria-busy={enviando} aria-keyshortcuts="Enter">
          {enviando ? "Enviando" : (
            <>
              <Icon nome="enviar" />
              Enviar
              <Atalho combo="enter" className="no-botao" />
            </>
          )}
        </button>
      </div>
    </form>
  );
}
