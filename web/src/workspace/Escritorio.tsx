import { FormEvent, useEffect, useState } from "react";
import { api } from "../api";
import {
  alterarUsuarios,
  convidar,
  lerEscritorio,
  MAXIMO_USUARIOS,
  removerDoEscritorio,
  sairDoEscritorio,
  type Assinatura,
  type Escritorio,
} from "../billing";
import { Esqueleto } from "../Skeleton";

const MINIMO = 3;

/** O escritório no painel do plano: o titular gerencia pessoas e usuários; o membro vê quem paga. */
export function PainelDoEscritorio({
  assinatura,
  onAssinatura,
}: {
  assinatura: Assinatura;
  onAssinatura: (assinatura: Assinatura | null) => void;
}) {
  const papel = assinatura.escritorio?.papel;
  const [dados, setDados] = useState<Escritorio | null>(null);
  const [convidado, setConvidado] = useState("");
  const [usuarios, setUsuarios] = useState(assinatura.escritorio?.usuarios ?? MINIMO);
  const [ocupado, setOcupado] = useState("");
  const [aviso, setAviso] = useState("");
  const [erro, setErro] = useState("");

  useEffect(() => {
    if (papel === "titular") {
      lerEscritorio().then(setDados).catch(() => setErro("Não foi possível ler o escritório."));
    }
  }, [papel]);

  async function fazer(rotulo: string, acao: () => Promise<string>) {
    setOcupado(rotulo);
    setErro("");
    setAviso("");
    try {
      setAviso(await acao());
    } catch (error) {
      setErro(error instanceof Error ? error.message : "Não foi possível concluir.");
    } finally {
      setOcupado("");
    }
  }

  if (papel === "membro") {
    return (
      <section className="escritorio" aria-labelledby="escritorio-titulo">
        <h3 id="escritorio-titulo">Escritório</h3>
        <p>
          Você usa o plano Escritório de <strong>{assinatura.escritorio?.titular}</strong>. Suas mensagens contam na franquia do escritório.
        </p>
        {erro ? <p className="erro" role="alert">{erro}</p> : null}
        <button
          type="button"
          className="secundario"
          disabled={ocupado !== ""}
          onClick={() =>
            void fazer("sair", async () => {
              await sairDoEscritorio();
              const me = await api<{ assinatura: Assinatura | null }>("/me");
              onAssinatura(me.assinatura);
              return "";
            })
          }
        >
          Sair do escritório
        </button>
      </section>
    );
  }

  const atuais = assinatura.escritorio?.usuarios ?? MINIMO;
  const vagas = dados?.vagas ?? 0;

  function enviarConvite(event: FormEvent) {
    event.preventDefault();
    const email = convidado.trim();
    void fazer("convidar", async () => {
      setDados(await convidar(email));
      setConvidado("");
      return `Convite enviado para ${email}.`;
    });
  }

  return (
    <section className="escritorio" aria-labelledby="escritorio-titulo">
      <h3 id="escritorio-titulo">Escritório</h3>
      {dados === null ? (
        <Esqueleto className="esqueleto-linha" />
      ) : (
        <>
          <p>
            {atuais} usuários · {vagas === 1 ? "1 vaga livre" : `${vagas} vagas livres`}
          </p>
          <ul className="escritorio-pessoas">
            <li>
              <span>{dados.titular}</span>
              <small>titular</small>
            </li>
            {(dados.membros ?? []).map((membro) => (
              <li key={membro.email}>
                <span>{membro.email}</span>
                <small>membro</small>
                <button
                  type="button"
                  className="texto"
                  disabled={ocupado !== ""}
                  onClick={() =>
                    void fazer(`remover-${membro.email}`, async () => {
                      setDados(await removerDoEscritorio(membro.email));
                      return `${membro.email} saiu do escritório.`;
                    })
                  }
                >
                  Remover
                </button>
              </li>
            ))}
            {(dados.convites ?? []).map((convite) => (
              <li key={convite.email}>
                <span>{convite.email}</span>
                <small>convite enviado</small>
                <button
                  type="button"
                  className="texto"
                  disabled={ocupado !== ""}
                  onClick={() =>
                    void fazer(`cancelar-${convite.email}`, async () => {
                      setDados(await removerDoEscritorio(convite.email));
                      return `O convite para ${convite.email} foi cancelado.`;
                    })
                  }
                >
                  Cancelar
                </button>
              </li>
            ))}
          </ul>
          <form className="escritorio-convite" onSubmit={enviarConvite}>
            <label htmlFor="convite-email">Convidar por e-mail</label>
            <div>
              <input
                id="convite-email"
                type="email"
                autoComplete="off"
                placeholder="nome@escritorio.com.br"
                value={convidado}
                onChange={(event) => setConvidado(event.target.value)}
                required
              />
              <button type="submit" className="acao" disabled={ocupado !== "" || vagas === 0} aria-busy={ocupado === "convidar"}>
                Convidar
              </button>
            </div>
            {vagas === 0 ? <small>Todas as vagas estão ocupadas. Aumente os usuários para convidar.</small> : null}
          </form>
          <div className="escritorio-usuarios">
            <label htmlFor="escritorio-quantos">Usuários</label>
            <div className="contador">
              <button type="button" aria-label="Menos um usuário" disabled={usuarios <= MINIMO} onClick={() => setUsuarios(usuarios - 1)}>
                −
              </button>
              <input
                id="escritorio-quantos"
                type="number"
                inputMode="numeric"
                min={MINIMO}
                max={MAXIMO_USUARIOS}
                value={usuarios}
                onChange={(event) => setUsuarios(Math.min(MAXIMO_USUARIOS, Math.max(MINIMO, Math.round(Number(event.target.value) || MINIMO))))}
              />
              <button type="button" aria-label="Mais um usuário" disabled={usuarios >= MAXIMO_USUARIOS} onClick={() => setUsuarios(usuarios + 1)}>
                +
              </button>
            </div>
            <button
              type="button"
              className="secundario"
              disabled={ocupado !== "" || usuarios === atuais}
              aria-busy={ocupado === "usuarios"}
              onClick={() =>
                void fazer("usuarios", async () => {
                  const resposta = await alterarUsuarios(usuarios);
                  onAssinatura(resposta.assinatura);
                  setDados(resposta.escritorio);
                  return `O escritório passa a ter ${usuarios} usuários.`;
                })
              }
            >
              Atualizar usuários
            </button>
            <small>O Stripe cobra ou credita a diferença proporcional ao período.</small>
          </div>
        </>
      )}
      {erro ? <p className="erro" role="alert">{erro}</p> : null}
      {aviso ? <p className="painel-status" role="status">{aviso}</p> : null}
    </section>
  );
}
