import { type FormEvent, useEffect, useRef, useState } from "react";
import { api } from "./api";
import { Esqueleto } from "./Skeleton";

const FECHA_SOZINHO = typeof HTMLDialogElement !== "undefined" && "closedBy" in HTMLDialogElement.prototype;

type TipoFeedback = "tribunal" | "duvida" | "problema" | "sugestao";

const OPCOES: { id: TipoFeedback; rotulo: string; dica: string }[] = [
  { id: "tribunal", rotulo: "Faltou tribunal", dica: "Qual tribunal ou ramo você precisava consultar?" },
  { id: "problema", rotulo: "Problema na busca", dica: "O que você tentou buscar e o que travou ou veio estranho?" },
  { id: "duvida", rotulo: "Dúvida", dica: "Qual é a sua dúvida sobre o JurisBusca ou sobre os planos?" },
  { id: "sugestao", rotulo: "Sugestão", dica: "O que deixaria a pesquisa mais útil no seu dia a dia?" },
];

export function Feedback({
  tribunal,
  onFechar,
  onEnviado,
}: {
  tribunal: string;
  onFechar: () => void;
  onEnviado: () => void;
}) {
  const [tipo, setTipo] = useState<TipoFeedback>("tribunal");
  const [mensagem, setMensagem] = useState("");
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(false);
  const dialogo = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const atual = dialogo.current;
    if (atual && !atual.open) {
      atual.showModal();
    }
  }, []);

  const escolhida = OPCOES.find((item) => item.id === tipo) ?? OPCOES[0];

  async function enviar(event: FormEvent) {
    event.preventDefault();
    if (mensagem.trim().length < 3) {
      setErro("Escreva pelo menos algumas palavras.");
      return;
    }
    setEnviando(true);
    setErro("");
    try {
      await api("/feedback", {
        method: "POST",
        body: JSON.stringify({ tipo, mensagem: mensagem.trim(), tribunal }),
      });
      onEnviado();
    } catch (error) {
      setErro(error instanceof Error ? error.message : "Não foi possível enviar o feedback.");
      setEnviando(false);
    }
  }

  return (
    <dialog
      ref={dialogo}
      className="painel-dialogo"
      aria-labelledby="feedback-titulo"
      onClose={onFechar}
      onCancel={(event) => {
        if (enviando) {
          event.preventDefault();
        }
      }}
      onClick={(event) => {
        if (!FECHA_SOZINHO && !enviando && event.target === event.currentTarget) {
          event.currentTarget.close();
        }
      }}
      {...({ closedby: enviando ? "none" : "any" } as object)}
    >
      <form className="painel-cartao feedback-cartao" onSubmit={enviar}>
        <p className="olho">Feedback</p>
        <h2 id="feedback-titulo">Fale com a equipe</h2>
        <p>Faltou algum tribunal, travou na busca ou ficou alguma dúvida? Vai direto para o nosso painel.</p>
        <div className="feedback-tipos" role="group" aria-label="Assunto">
          {OPCOES.map((item) => (
            <button
              key={item.id}
              type="button"
              aria-pressed={tipo === item.id}
              onClick={() => setTipo(item.id)}
            >
              {item.rotulo}
            </button>
          ))}
        </div>
        <label className="sr" htmlFor="feedback-texto">Mensagem</label>
        <textarea
          id="feedback-texto"
          rows={4}
          maxLength={1000}
          placeholder={escolhida.dica}
          value={mensagem}
          onChange={(event) => setMensagem(event.target.value)}
          required
        />
        {erro ? <p className="erro" role="alert">{erro}</p> : null}
        <div className="painel-acoes">
          <button type="submit" className="acao" disabled={enviando} aria-busy={enviando}>
            {enviando ? <Esqueleto className="esqueleto-no-botao" /> : "Enviar"}
          </button>
          <button type="button" className="secundario" disabled={enviando} onClick={() => dialogo.current?.close()}>
            Cancelar
          </button>
        </div>
      </form>
    </dialog>
  );
}
