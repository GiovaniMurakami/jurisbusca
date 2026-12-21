import { FormEvent, useEffect, useMemo, useRef, useState } from "react";
import { api, type ConversaAberta } from "./api";
import { aceitarConvitePendente, type Assinatura } from "./billing";
import { emCampo, useAtalhos } from "./atalhos";
import { PilhaDeAvisos, useAvisos } from "./Avisos";
import { lerCache, revalidar } from "./cache";
import { baixar, conversaEmMarkdown, conversaEmWord, nomeDoArquivo } from "./citacao";
import { MenuDeComandos } from "./Comandos";
import { Feedback } from "./Feedback";
import { PainelApagar } from "./PainelApagar";
import { useArrastar, useEstreito, useFechar } from "./gestos";
import { useDitado } from "./speech";
import { useEstavel } from "./estavel";
import { comTransicao } from "./transicao";
import {
  definirTribunal,
  ramoTribunal,
  tribunalSalvo,
  TRIBUNAIS,
  ultimoDoRamo,
  type CodigoTribunal,
  type Ramo,
} from "./tribunais";
import { falhar } from "./workspace/apoio";
import { Barra } from "./workspace/Barra";
import { comandosDoWorkspace } from "./workspace/comandos";
import { Compositor } from "./workspace/Compositor";
import { Fio } from "./workspace/Fio";
import { Lateral } from "./workspace/Lateral";
import { Plano } from "./workspace/Plano";
import { useAcoesDaLista } from "./workspace/useAcoesDaLista";
import { useAnexo } from "./workspace/useAnexo";
import { useAssinatura } from "./workspace/useAssinatura";
import { useEnvio } from "./workspace/useEnvio";
import { useLista } from "./workspace/useLista";

export function Workspace({
  email,
  onLeave,
  onUnauthorized,
}: {
  email: string;
  onLeave: () => void;
  onUnauthorized: () => void;
}) {
  const [aberta, setAberta] = useState<ConversaAberta | null>(null);
  const [abrindo, setAbrindo] = useState(false);
  const [pergunta, setPergunta] = useState("");
  const [erro, setErro] = useState("");
  const [menu, setMenu] = useState(false);
  const [comandos, setComandos] = useState(false);
  const [novaPronta, setNovaPronta] = useState(false);
  const [painel, setPainel] = useState(false);
  const [feedback, setFeedback] = useState(false);
  const [apagandoConta, setApagandoConta] = useState(false);
  const [tribunal, setTribunal] = useState<CodigoTribunal>(tribunalSalvo);
  const perguntaRef = useRef<HTMLTextAreaElement>(null);
  const ladoRef = useRef<HTMLElement>(null);
  const fimRef = useRef<HTMLDivElement>(null);
  const novaTimer = useRef(0);
  const estreito = useEstreito();
  const avisos = useAvisos();
  const { ouvindo, comecar, parar } = useDitado(setPergunta, setErro);
  const [assinatura, setAssinatura] = useAssinatura(email, setErro);
  const lista = useLista(email, onUnauthorized, setErro);
  const anexo = useAnexo(setErro);
  const envio = useEnvio({
    aberta,
    setAberta,
    lista,
    anexo,
    tribunal,
    assinatura,
    setAssinatura,
    setPergunta,
    setErro,
    pararDitado: parar,
    avisos,
    onUnauthorized,
  });
  const acoes = useAcoesDaLista({ lista, aberta, nova, abrir, avisos, setErro, onUnauthorized, onLeave });

  useFechar(menu && estreito, () => setMenu(false));
  useArrastar(ladoRef, { eixo: "x", sentido: -1, aoDispensar: () => setMenu(false), ativo: estreito && menu });

  useEffect(() => () => window.clearTimeout(novaTimer.current), []);

  useEffect(() => {
    aceitarConvitePendente()
      .then(async (titular) => {
        if (!titular) {
          return;
        }
        const me = await api<{ assinatura: Assinatura | null }>("/me");
        setAssinatura(me.assinatura);
        avisos.mostrar({ texto: `Você entrou no escritório de ${titular}.` });
      })
      .catch((error) => avisos.mostrar({ texto: error instanceof Error ? error.message : "O convite não foi aceito.", tom: "erro", duracao: 9000 }));
  }, []);

  useEffect(() => {
    const reduzido = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    fimRef.current?.scrollIntoView({ block: "end", behavior: reduzido ? "auto" : "smooth" });
  }, [aberta, envio.pendente, envio.enviando]);

  async function abrir(id: string) {
    envio.deixarEnvio();
    const atual = envio.envioRef.current;
    setErro("");
    setMenu(false);
    const chave = lista.chaveConversa(id);
    const guardada = lerCache<ConversaAberta>(chave);
    if (guardada) {
      comTransicao(() => {
        setAbrindo(false);
        setAberta(guardada);
      }, "conversa");
    } else {
      setAbrindo(true);
    }
    try {
      const fresca = await revalidar(chave, () => api<ConversaAberta>(`/conversations/${id}`));
      if (envio.envioRef.current !== atual) {
        return;
      }
      if (!guardada) {
        comTransicao(() => {
          setAbrindo(false);
          setAberta(fresca);
        }, "conversa");
      } else if (JSON.stringify(fresca) !== JSON.stringify(guardada)) {
        setAberta(fresca);
      }
    } catch (error) {
      if (envio.envioRef.current === atual && !guardada) {
        falhar(error, onUnauthorized, setErro);
      }
    } finally {
      if (envio.envioRef.current === atual) {
        setAbrindo(false);
      }
    }
  }

  function nova() {
    envio.deixarEnvio();
    parar();
    setAberta(null);
    setErro("");
    setMenu(false);
  }

  function abrirNova() {
    const seguia = envio.enviando;
    comTransicao(nova, "conversa");
    setNovaPronta(true);
    if (seguia) {
      avisos.mostrar({ texto: "A mensagem segue na lista." });
    }
    window.clearTimeout(novaTimer.current);
    novaTimer.current = window.setTimeout(() => setNovaPronta(false), 1400);
    window.requestAnimationFrame(() => perguntaRef.current?.focus());
  }

  function exportar(formato: "md" | "doc") {
    if (!aberta?.mensagens.length) {
      return;
    }
    const titulo = aberta.titulo || "Conversa";
    if (formato === "md") {
      baixar(nomeDoArquivo(titulo, "md"), conversaEmMarkdown(titulo, aberta.mensagens), "text/markdown;charset=utf-8");
    } else {
      baixar(nomeDoArquivo(titulo, "doc"), conversaEmWord(titulo, aberta.mensagens), "application/msword");
    }
    avisos.mostrar({ texto: formato === "md" ? "Conversa exportada em Markdown." : "Conversa exportada para o Word." });
  }

  function escolherRamo(proximo: Ramo) {
    if (ramoTribunal(tribunal) === proximo) {
      return;
    }
    escolherTribunal(ultimoDoRamo(proximo));
  }

  function escolherTribunal(codigo: CodigoTribunal) {
    const item = TRIBUNAIS.find((entrada) => entrada.codigo === codigo);
    if (!item?.pronto) {
      return;
    }
    setTribunal(codigo);
    definirTribunal(codigo);
  }

  function ditar() {
    if (ouvindo) {
      parar();
      return;
    }
    setErro("");
    comecar(pergunta);
  }

  function enviar(event: FormEvent) {
    event.preventDefault();
    void envio.enviarTexto(pergunta, false);
  }

  useAtalhos(
    {
      "mod+k": () => setComandos((atual) => !atual),
      "mod+shift+o": () => {
        setComandos(false);
        abrirNova();
      },
      "/": () => perguntaRef.current?.focus(),
      "mod+z": (event) => (emCampo(event.target) ? false : avisos.desfazerUltimo()),
    },
    !painel && !feedback && !apagandoConta,
  );

  const mensagens = useMemo(
    () => (envio.pendente ? [...(aberta?.mensagens ?? []), envio.pendente] : (aberta?.mensagens ?? [])),
    [aberta, envio.pendente],
  );
  const pedirRecorte = useEstavel(envio.pedirRecorte);
  const enviarExemplo = useEstavel((texto: string) => void envio.enviarTexto(texto, false));
  const cancelarEnvio = useEstavel(envio.cancelarEnvio);
  const listaDeComandos = comandosDoWorkspace({
    aberta,
    conversas: lista.conversas,
    arquivadas: lista.arquivadas,
    tribunal,
    ouvindo,
    novaConversa: abrirNova,
    focarPergunta: () => perguntaRef.current?.focus(),
    anexar: () => anexo.arquivoRef.current?.click(),
    ditar,
    compartilhar: (id) => void acoes.compartilhar(id),
    exportar,
    mudarArquivo: (id) => void acoes.mudarArquivo(id),
    apagar: acoes.apagar,
    escolherTribunal,
    abrir: (id) => void abrir(id),
    mostrarLista: lista.mostrarLista,
    abrirPlano: () => setPainel(true),
    abrirFeedback: () => setFeedback(true),
    sair: () => void acoes.sair(),
  });

  return (
    <div className="aplicacao">
      <Lateral
        ladoRef={ladoRef}
        aberta={menu}
        estreito={estreito}
        onFechar={() => setMenu(false)}
        novaPronta={novaPronta}
        onNova={abrirNova}
        arquivadas={lista.arquivadas}
        onLista={lista.mostrarLista}
        carregando={lista.carregando}
        conversas={lista.conversas}
        abertaId={aberta?.id}
        copiado={acoes.copiado}
        onAbrir={(id) => void abrir(id)}
        onPrecarregar={lista.precarregar}
        onArquivar={(id) => void acoes.mudarArquivo(id)}
        onCompartilhar={(id) => void acoes.compartilhar(id)}
        onApagar={acoes.apagar}
        email={email}
        assinatura={assinatura}
        onPlano={() => setPainel(true)}
        onFeedback={() => {
          setMenu(false);
          setFeedback(true);
        }}
        onSair={() => void acoes.sair()}
      />
      <Plano
        aberto={painel}
        email={email}
        assinatura={assinatura}
        onAssinatura={setAssinatura}
        onFechar={() => setPainel(false)}
        onApagar={() => {
          setPainel(false);
          setApagandoConta(true);
        }}
        onUnauthorized={onUnauthorized}
      />
      {apagandoConta ? (
        <PainelApagar
          onFechar={() => setApagandoConta(false)}
          onApagada={() => {
            setApagandoConta(false);
            onLeave();
          }}
        />
      ) : null}
      {feedback ? (
        <Feedback
          tribunal={tribunal}
          onFechar={() => setFeedback(false)}
          onEnviado={() => {
            setFeedback(false);
            avisos.mostrar({ texto: "Obrigado! Seu feedback já apareceu no nosso painel." });
          }}
        />
      ) : null}
      <MenuDeComandos aberto={comandos} comandos={listaDeComandos} onFechar={() => setComandos(false)} />
      <PilhaDeAvisos avisos={avisos.avisos} onRemover={avisos.remover} />
      <section className="conversa">
        <Barra
          menu={menu}
          onMenu={() => setMenu((value) => !value)}
          abrindo={abrindo}
          titulo={aberta?.titulo || "JurisBusca"}
          onComandos={() => setComandos(true)}
          tribunal={tribunal}
          travado={envio.enviando}
          onRamo={escolherRamo}
          onTribunal={escolherTribunal}
        />
        <Fio
          avisoCopia={acoes.avisoCopia}
          abrindo={abrindo}
          mensagens={mensagens}
          destaque={envio.destaque}
          onRecorte={pedirRecorte}
          onExemplo={enviarExemplo}
          enviando={envio.enviando}
          emEnvio={envio.emEnvio}
          tribunal={tribunal}
          onCancelar={cancelarEnvio}
          fimRef={fimRef}
        />
        <Compositor
          assinatura={assinatura}
          erro={erro}
          onRepetir={() => void envio.enviarTexto(pergunta, false)}
          pergunta={pergunta}
          onPergunta={setPergunta}
          perguntaRef={perguntaRef}
          enviando={envio.enviando}
          ouvindo={ouvindo}
          onDitar={ditar}
          anexo={anexo}
          semPeticao={assinatura?.peticao === false}
          onEnviar={enviar}
        />
      </section>
    </div>
  );
}
