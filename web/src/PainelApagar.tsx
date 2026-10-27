import { FormEvent, useEffect, useRef, useState } from "react";
import { api } from "./api";
import { Esqueleto } from "./Skeleton";

// Com closedby, o navegador fecha no clique fora e no Esc. Sem ele, o clique no fundo fecha por aqui.
const FECHA_SOZINHO = typeof HTMLDialogElement !== "undefined" && "closedBy" in HTMLDialogElement.prototype;

export function PainelApagar({ onFechar, onApagada }: { onFechar: () => void; onApagada: () => void }) {
  const [senha, setSenha] = useState("");
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(false);
  const dialogo = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const atual = dialogo.current;
    if (atual && !atual.open) {
      atual.showModal();
    }
  }, []);

  async function confirmar(event: FormEvent) {
    event.preventDefault();
    setEnviando(true);
    setErro("");
    try {
      await api("/conta", { method: "DELETE", body: JSON.stringify({ password: senha }) });
      onApagada();
    } catch (error) {
      setErro(error instanceof Error ? error.message : "Não foi possível apagar a conta.");
      setEnviando(false);
    }
  }

  return (
    <dialog
      ref={dialogo}
      className="painel-dialogo"
      aria-labelledby="apagar-titulo"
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
      <form className="painel-cartao" onSubmit={confirmar}>
        <p className="olho">Conta</p>
        <h2 id="apagar-titulo">Apagar conta</h2>
        <p>As conversas, os links compartilhados e a assinatura no Stripe saem juntos. A sessão nos outros aparelhos deixa de valer.</p>
        <label htmlFor="senha-apagar">Senha</label>
        <input
          id="senha-apagar"
          type="password"
          autoComplete="current-password"
          value={senha}
          onChange={(event) => setSenha(event.target.value)}
          required
        />
        {erro ? <p className="erro" role="alert">{erro}</p> : null}
        <div className="painel-acoes">
          <button type="submit" className="perigo" disabled={enviando} aria-busy={enviando}>
            {enviando ? <Esqueleto className="esqueleto-no-botao" /> : "Apagar conta"}
          </button>
          <button type="button" className="secundario" disabled={enviando} onClick={() => dialogo.current?.close()}>
            Cancelar
          </button>
        </div>
      </form>
    </dialog>
  );
}
