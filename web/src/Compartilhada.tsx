import { useEffect, useState } from "react";
import { Answer } from "./Answer";
import { Mensagem, api } from "./api";
import { Retrato } from "./brand";
import { Icon } from "./icons";
import { Esqueleto, EsqueletoFio } from "./Skeleton";
import { BotaoTema } from "./modo";
import { nomeTribunal } from "./tribunais";

export function Compartilhada({ token, onHome }: { token: string; onHome: () => void }) {
  const [titulo, setTitulo] = useState("");
  const [mensagens, setMensagens] = useState<Mensagem[] | null>(null);
  const [erro, setErro] = useState("");

  useEffect(() => {
    let ativo = true;
    api<{ titulo: string; mensagens: Mensagem[] }>(`/compartilhamentos/${encodeURIComponent(token)}`)
      .then((payload) => {
        if (!ativo) {
          return;
        }
        setTitulo(payload.titulo);
        setMensagens(payload.mensagens);
      })
      .catch((error) => {
        if (ativo) {
          setErro(error instanceof Error ? error.message : "Este link não está mais disponível.");
        }
      });
    return () => {
      ativo = false;
    };
  }, [token]);

  return (
    <main className="leitura">
      <header>
        <div>
          <p className="olho">Conversa compartilhada</p>
          <h1>
            {mensagens === null && !erro ? (
              <>
                <span className="sr">Carregando a conversa</span>
                <Esqueleto className="esqueleto-titulo" />
              </>
            ) : (
              titulo || "JurisBusca"
            )}
          </h1>
        </div>
        <div className="leitura-acoes">
          <BotaoTema />
          <button type="button" className="texto" onClick={onHome}>
            <Icon nome="casa" />
            Início
          </button>
        </div>
      </header>
      {erro ? <p className="erro">{erro}</p> : null}
      {mensagens === null && !erro ? <EsqueletoFio rotulo="Carregando a conversa" /> : null}
      {mensagens && mensagens.length === 0 ? <p className="linha">Esta conversa ainda não tem mensagens.</p> : null}
      <div className="leitura-fio">
        {mensagens?.map((mensagem, index) =>
          mensagem.papel === "user" ? (
            <p className="eu" key={`${mensagem.quando}-${index}`}>
              <span className="sr">Você</span>
              {mensagem.tribunal ? <small>{nomeTribunal(mensagem.tribunal)}</small> : null}
              {mensagem.texto}
              {mensagem.anexo ? <small>Arquivo anexado</small> : null}
            </p>
          ) : (
            <div className="fala" key={`${mensagem.quando}-${index}`}>
              <Retrato />
              <div className="resposta">
                <span className="sr">JurisBusca</span>
                <Answer text={mensagem.texto} />
              </div>
            </div>
          ),
        )}
      </div>
    </main>
  );
}
