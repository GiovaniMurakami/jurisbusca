import type { RefObject } from "react";
import type { Conversa } from "../api";
import { Atalho, ariaAtalho } from "../atalhos";
import type { Assinatura } from "../billing";
import { Wordmark } from "../brand";
import { Icon } from "../icons";
import { Esqueleto, EsqueletoLista } from "../Skeleton";

/** A gaveta com nova conversa, a lista (ou as arquivadas) e a conta. */
export function Lateral({
  ladoRef,
  aberta,
  estreito,
  onFechar,
  novaPronta,
  onNova,
  arquivadas,
  onLista,
  carregando,
  conversas,
  abertaId,
  copiado,
  onAbrir,
  onPrecarregar,
  onArquivar,
  onCompartilhar,
  onApagar,
  email,
  assinatura,
  onPlano,
  onFeedback,
  onSair,
}: {
  ladoRef: RefObject<HTMLElement | null>;
  aberta: boolean;
  estreito: boolean;
  onFechar: () => void;
  novaPronta: boolean;
  onNova: () => void;
  arquivadas: boolean;
  onLista: (arquivada: boolean) => void;
  carregando: boolean;
  conversas: Conversa[];
  abertaId: string | undefined;
  copiado: string;
  onAbrir: (id: string) => void;
  onPrecarregar: (id: string) => void;
  onArquivar: (id: string) => void;
  onCompartilhar: (id: string) => void;
  onApagar: (id: string) => void;
  email: string;
  assinatura: Assinatura | null | undefined;
  onPlano: () => void;
  onFeedback: () => void;
  onSair: () => void;
}) {
  return (
    <>
      <button
        type="button"
        className="cortina"
        data-estado={aberta ? "aberto" : "fechado"}
        aria-label="Fechar conversas"
        aria-hidden={!aberta}
        tabIndex={aberta ? 0 : -1}
        onClick={onFechar}
      />
      <aside ref={ladoRef} className={aberta ? "aberta" : ""} inert={estreito && !aberta ? true : undefined}>
        <div className="lado-topo">
          <Wordmark />
          <button
            type="button"
            className={novaPronta ? "confirmada" : undefined}
            aria-label={novaPronta ? "Nova conversa aberta" : "Nova conversa"}
            aria-keyshortcuts={ariaAtalho("mod+shift+o")}
            onClick={onNova}
          >
            <Icon nome={novaPronta ? "check" : "mais"} />
            {novaPronta ? "Nova conversa aberta" : "Nova conversa"}
            {novaPronta ? null : <Atalho combo="mod+shift+o" className="no-botao" />}
          </button>
          <div className="pilulas" role="tablist" aria-label="Lista de conversas" data-selecao={arquivadas ? "arquivadas" : "conversas"}>
            <button type="button" role="tab" aria-selected={!arquivadas} onClick={() => onLista(false)}>
              Conversas
            </button>
            <button type="button" role="tab" aria-selected={arquivadas} onClick={() => onLista(true)}>
              Arquivadas
            </button>
          </div>
        </div>
        <ul className="lista" key={arquivadas ? "arquivadas" : "conversas"}>
          {carregando ? (
            <EsqueletoLista />
          ) : conversas.length === 0 ? (
            <li className="lista-espera">{arquivadas ? "Nenhuma conversa arquivada." : "Nenhuma conversa ainda."}</li>
          ) : (
            conversas.map((conversa) => (
              <li key={conversa.id} className={abertaId === conversa.id ? "item ativo" : "item"}>
                <button
                  type="button"
                  className="item-abrir"
                  onClick={() => onAbrir(conversa.id)}
                  onPointerEnter={(event) => event.pointerType === "mouse" && onPrecarregar(conversa.id)}
                  onPointerDown={() => onPrecarregar(conversa.id)}
                  onFocus={() => onPrecarregar(conversa.id)}
                >
                  <Icon nome="mensagem" />
                  <span className="item-texto">
                    <strong>{conversa.titulo}</strong>
                    <span className={copiado === conversa.id ? "item-aviso" : undefined}>
                      {copiado === conversa.id ? "Link copiado." : (conversa.previa || "Sem mensagens")}
                    </span>
                  </span>
                </button>
                <div className="item-acoes">
                  <button
                    type="button"
                    aria-label={arquivadas ? `Restaurar ${conversa.titulo}` : `Arquivar ${conversa.titulo}`}
                    title={arquivadas ? "Restaurar" : "Arquivar"}
                    onClick={() => onArquivar(conversa.id)}
                  >
                    <Icon nome={arquivadas ? "restaurar" : "arquivo"} />
                  </button>
                  <button
                    type="button"
                    className={copiado === conversa.id ? "copiado" : undefined}
                    aria-label={copiado === conversa.id ? `Link copiado de ${conversa.titulo}` : `Compartilhar ${conversa.titulo}`}
                    title="Compartilhar"
                    onClick={(event) => {
                      event.stopPropagation();
                      onCompartilhar(conversa.id);
                    }}
                  >
                    <Icon nome={copiado === conversa.id ? "check" : "compartilhar"} />
                  </button>
                  <button
                    type="button"
                    className="apagar"
                    aria-label={`Apagar ${conversa.titulo}`}
                    title="Apagar"
                    onClick={() => onApagar(conversa.id)}
                  >
                    <Icon nome="lixeira" />
                  </button>
                </div>
              </li>
            ))
          )}
        </ul>
        <footer className="conta">
          <button type="button" className="quem" aria-label="Gerenciar plano" onClick={onPlano}>
            <Icon nome="pessoa" />
            <span>
              <strong>{email}</strong>
              <small>
                {assinatura === undefined ? (
                  <Esqueleto className="esqueleto-linha curta" />
                ) : assinatura ? (
                  `Plano ${assinatura.nome}${assinatura.ilimitado ? "" : ` · ${assinatura.usadas} de ${assinatura.mensagens}`}`
                ) : (
                  "Sem plano"
                )}
              </small>
            </span>
          </button>
          <div className="conta-acoes">
            <button type="button" className="texto" title="Enviar dúvida ou pedir um tribunal" onClick={onFeedback}>
              <Icon nome="mensagem" />
              Feedback
            </button>
            <button type="button" className="texto" onClick={onSair}>
              <Icon nome="sair" />
              Sair
            </button>
          </div>
        </footer>
      </aside>
    </>
  );
}
