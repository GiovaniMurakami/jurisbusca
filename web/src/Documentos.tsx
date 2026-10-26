import { FormEvent, ReactNode, useState } from "react";
import { api, enderecoDoMcp } from "./api";
import { Wordmark } from "./brand";
import { Esqueleto } from "./Skeleton";
import { BotaoTema } from "./modo";

export const VERSAO_TERMOS = "2026-10-25";
export const CONTATO = "giovani.murakami@outlook.com";

export function Termos({ onHome, onAbrir }: { onHome: () => void; onAbrir: (path: string) => void }) {
  return (
    <Documento titulo="Termos de uso" onHome={onHome} onAbrir={onAbrir}>
      <p>
        O JurisBusca pesquisa jurisprudência publicada de segundo grau. Sem tribunal na pergunta, a busca é o TJSP.
        O mesmo serviço lê o e-SAJ do TJAC, do TJAL, do TJAM e do TJMS, a consulta pública do TJBA, do TJDFT, do TJES, do TJPA e do TJSC, e os TRTs da 1ª à 24ª Região na consulta nacional da Justiça do Trabalho.
        As outras siglas estaduais entram no seletor e a resposta explica o limite da página.
      </p>
      <h2>O que a resposta é</h2>
      <p>
        A leitura é do que o tribunal publicou. Não é parecer, não estima chance de êxito e não diz como um caso deve ser julgado.
        Cada decisão citada traz processo, classe, órgão, data, a ementa oficial e o link. A resposta lista as decisões desta página.
        O número informado como quantidade encontrada é o total do tribunal, não o tamanho dessa amostra.
      </p>
      <p>
        Antes da primeira pesquisa, a conta confirma o filtro. Uma frase que já traz o tema e o período pesquisa na hora. Uma pergunta aberta ainda pode seguir para o modelo.
        Quando a ferramenta devolve decisões, o texto da resposta sai delas. Quando não devolve, a frase pode ser do modelo e não substitui o acórdão.
      </p>
      <h2>Plano e pagamento</h2>
      <p>
        O plano Pro custa R$ 79 por mês e inclui 300 mensagens naquele período. O plano Premium custa R$ 149 por mês e não tem limite de mensagens.
        Cada envio concluído na conversa conta uma mensagem.
        O pagamento é feito no Stripe. Cancelar a renovação mantém o plano até o fim do período já pago.
        Uma franquia ilimitada já gravada neste período segue até a renovação. O período seguinte entra com a franquia do plano vigente.
      </p>
      <p>
        Nos sete dias seguintes à primeira cobrança, dá para pedir o cancelamento e a devolução pelo e-mail {CONTATO}.
        Apagar a conta encerra o cliente no Stripe a partir desse momento.
      </p>
      <h2>A página do tribunal</h2>
      <p>
        A consulta lê a página pública do tribunal, uma página por vez. O tribunal pode recusar, pedir captcha ou ficar fora do ar.
        O texto de uma petição segue uma vez para a consulta e não fica gravado. O histórico guarda a pergunta, a resposta e só a marca de que houve anexo.
      </p>
      <h2>A conta</h2>
      <p>
        A pessoa pode apagar a conta com a senha. Saem o perfil, as conversas, os links compartilhados e as sessões.
        Um link compartilhado fica público para quem o tiver, até a conversa ou a conta ser apagada.
      </p>
    </Documento>
  );
}

export function Privacidade({ onHome, onAbrir }: { onHome: () => void; onAbrir: (path: string) => void }) {
  return (
    <Documento titulo="Política de privacidade" onHome={onHome} onAbrir={onAbrir}>
      <p>
        Esta política descreve o que o JurisBusca trata para prestar a pesquisa. A versão vigente é {VERSAO_TERMOS}.
        O contato do responsável, também para os direitos da LGPD, é {CONTATO}.
      </p>
      <h2>Dados da conta</h2>
      <p>
        A conta guarda e-mail, hash da senha, a versão dos termos aceita e a data desse aceite.
        A sessão fica no cookie <code>tjsp_sessao</code>, HttpOnly, por 14 dias. O token não vai para o armazenamento da página.
        Som e corte escolhida ficam no navegador, nas chaves locais, e não seguem para o servidor.
      </p>
      <h2>Dados da pesquisa</h2>
      <p>
        A conversa guarda a pergunta e a resposta. O texto integral de uma petição anexada não fica gravado.
        A pergunta pode trazer nome e dado de cliente do advogado. Quem cola esse conteúdo responde pela base que autoriza o envio.
        Compartilhar a conversa cria um link. Quem tem o link lê o título e as mensagens, sem conta.
      </p>
      <h2>Quem recebe</h2>
      <p>
        A conta, as conversas e os registros de uso ficam na Amazon Web Services, na região us-east-1.
        A pergunta segue para o Amazon Bedrock, na mesma região, para gerar a resposta quando a leitura da frase não resolve a consulta.
        O pagamento fica com o Stripe, que recebe o e-mail e os identificadores da assinatura.
        A consulta também chega à página pública do tribunal escolhido.
      </p>
      <h2>Publicidade</h2>
      <p>
        O site carrega o Google AdSense, conta <code>ca-pub-7785538630070819</code>. O Google recebe o endereço da página aberta e pode gravar um cookie para medir a exibição e escolher o anúncio.
        O arquivo <code>ads.txt</code> na raiz publica essa conta.
      </p>
      <p>
        Essa guarda nos Estados Unidos é transferência internacional. Os contratos da AWS e do Stripe cobrem o tratamento feito por eles.
      </p>
      <h2>Por quanto tempo</h2>
      <p>
        A conversa permanece até ser apagada, ou até a conta ser apagada. A sessão expira em 14 dias.
        O registro da função guarda o pedido por uma semana e pode conter a pergunta.
      </p>
      <h2>Direitos</h2>
      <p>
        Dá para confirmar o tratamento, acessar as conversas na própria conta, corrigir o que foi escrito numa conversa nova e apagar a conta.
        Apagar a conta não depende de um aceite novo. Para acesso em outro formato, correção do e-mail ou uma dúvida, escreva para {CONTATO}.
      </p>
      <p>
        Sem o aceite da versão vigente, a conta nova não abre e a conta já existente não envia mensagem nova nem inicia outro pagamento.
        A leitura das conversas, o cancelamento da renovação e a exclusão da conta continuam disponíveis.
      </p>
    </Documento>
  );
}

function claudeCode(endereco: string) {
  return `claude mcp add --transport http jurisbusca ${endereco}`;
}

function cursor(endereco: string) {
  return `{
  "mcpServers": {
    "jurisbusca": {
      "url": "${endereco}",
      "headers": {
        "Authorization": "Bearer SEU_TOKEN"
      }
    }
  }
}`;
}

function vscode(endereco: string) {
  return `{
  "servers": {
    "jurisbusca": {
      "type": "http",
      "url": "${endereco}",
      "headers": {
        "Authorization": "Bearer SEU_TOKEN"
      }
    }
  }
}`;
}

export function Conexao({ onHome, onAbrir }: { onHome: () => void; onAbrir: (path: string) => void }) {
  const endereco = enderecoDoMcp();
  return (
    <Documento titulo="Conectar uma IA" olho="MCP" onHome={onHome} onAbrir={onAbrir}>
      <p>
        A conta do JurisBusca vira a ferramenta <code>consultar_jurisprudencia</code> no Claude, no Cursor, no VS Code e em qualquer cliente que fale MCP por HTTP.
        No Claude do site e no Claude Code a pessoa entra com o e-mail e a senha. No Cursor e no VS Code, a autorização é o token gerado nesta conta.
        Cada consulta gasta uma mensagem do plano.
      </p>
      <h2>Endereço</h2>
      <Exemplo texto={endereco} />
      <p>
        Produção publica <code>https://api.jurisbusca.com.br/mcp</code>. Homologação publica <code>https://homologapi.jurisbusca.com.br/mcp</code>.
        O login e o token ficam no ambiente da página aberta.
      </p>
      <h2>Claude no site</h2>
      <p>
        Em Configurações, abra Conectores e adicione um conector personalizado. O nome pode ser JurisBusca. O endereço é o de cima.
        Em Authentication, escolha Sign in now. Em OAuth client, Claude’s published identity ou Register automatically servem.
        O transporte fica em Streamable HTTP. O Claude abre o login desta conta e a pessoa autoriza.
      </p>
      <p>
        A conta precisa da assinatura vigente e do aceite dos termos. Sem esse aceite, o login mostra a opção de aceitar. Trocar a senha ou apagar a conta encerra o acesso.
      </p>
      <h2>Claude Code</h2>
      <p>No terminal, adicione o conector com o endereço desta página.</p>
      <Exemplo texto={claudeCode(endereco)} />
      <p>
        Abra o Claude Code e digite <code>/mcp</code>. Escolha jurisbusca e autentique.
        O navegador abre o login desta conta. Entre com o e-mail e a senha e autorize.
        O mesmo login sai no terminal com <code>claude mcp login jurisbusca</code>.
      </p>
      <p>
        A conta precisa da assinatura vigente e do aceite dos termos. Sem esse aceite, o login mostra a opção de aceitar. Trocar a senha ou apagar a conta encerra o acesso.
        Quem já coloca o token no cabeçalho <code>Authorization</code> continua com ele. Sem esse cabeçalho, o Claude Code abre o login.
      </p>
      <h2>Token</h2>
      <p>
        O Cursor e o VS Code usam o token. Entre na conta, abra Gerenciar plano e escolha Gerar conexão.
        O endereço e o token aparecem nessa tela. A autorização vai no cabeçalho <code>Authorization</code>. O valor é <code>Bearer</code>, um espaço e o token.
      </p>
      <p>
        O token vale 90 dias. Gerar de novo substitui o anterior. Trocar a senha ou apagar a conta encerra o token. Sair da página mantém o token.
        Um token compartilhado pesquisa e gasta as mensagens de quem o gerou.
      </p>
      <h2>Cursor</h2>
      <p>
        Em Cursor Settings, abra MCP e adicione o servidor, ou grave o bloco em <code>.cursor/mcp.json</code>.
        Troque <code>SEU_TOKEN</code> pelo token da conta.
      </p>
      <Exemplo texto={cursor(endereco)} />
      <h2>VS Code</h2>
      <p>No <code>mcp.json</code> do VS Code, troque <code>SEU_TOKEN</code> pelo token da conta.</p>
      <Exemplo texto={vscode(endereco)} />
      <h2>A ferramenta</h2>
      <p>
        O nome é <code>consultar_jurisprudencia</code>. <code>pergunta</code> leva o tema, o período ou o número do processo.
        <code>tribunal</code> leva a sigla, como TJSP, TJBA ou TRT2. Sem sigla, a busca é o TJSP. TRT1 a TRT24 são as regiões do trabalho.
        <code>documento</code> é o texto de uma petição, opcional, com no máximo 12 mil caracteres.
      </p>
      <p>
        A leitura é do que o tribunal publicou. A resposta cita processo, classe, órgão, data, a ementa e o link.
        Não é parecer, não estima chance de êxito e não diz como um caso deve ser julgado.
      </p>
    </Documento>
  );
}

function Exemplo({ texto }: { texto: string }) {
  const [estado, setEstado] = useState<"copiado" | "falha" | "">("");

  return (
    <div className="exemplo">
      <pre><code>{texto}</code></pre>
      <button
        type="button"
        onClick={() => {
          void copiar(texto).then((ok) => setEstado(ok ? "copiado" : "falha"));
        }}
      >
        {estado === "copiado" ? "Copiado" : "Copiar"}
      </button>
      {estado === "falha" ? <p className="erro" role="alert">Não foi possível copiar. Selecione o texto.</p> : null}
    </div>
  );
}

async function copiar(texto: string) {
  try {
    await navigator.clipboard.writeText(texto);
    return true;
  } catch {
    return false;
  }
}

function Documento({
  titulo,
  olho,
  onHome,
  onAbrir,
  children,
}: {
  titulo: string;
  olho?: string;
  onHome: () => void;
  onAbrir: (path: string) => void;
  children: ReactNode;
}) {
  return (
    <div className="inicio">
      <header className="topo">
        <div className="topo-miolo">
          <button type="button" className="marca-botao" onClick={onHome}>
            <Wordmark />
          </button>
          <BotaoTema />
        </div>
      </header>
      <main className="documento">
        <p className="olho">{olho ?? `Versão ${VERSAO_TERMOS}`}</p>
        <h1>{titulo}</h1>
        {children}
      </main>
      <footer className="rodape">
        <Wordmark />
        <Links onAbrir={onAbrir} />
      </footer>
    </div>
  );
}

export function Rodape({ onAbrir }: { onAbrir: (path: string) => void }) {
  return (
    <footer className="rodape">
      <Wordmark />
      <Links onAbrir={onAbrir} />
    </footer>
  );
}

export function Aceite({
  onAceito,
  onLeave,
  onAbrir,
}: {
  onAceito: () => void;
  onLeave: () => void;
  onAbrir: (path: string) => void;
}) {
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState("");
  const [apagando, setApagando] = useState(false);

  async function aceitar(event: FormEvent) {
    event.preventDefault();
    setEnviando(true);
    setErro("");
    try {
      await api("/conta/termos", { method: "POST", body: JSON.stringify({ aceite: true }) });
      onAceito();
    } catch (error) {
      setErro(error instanceof Error ? error.message : "Não foi possível registrar o aceite.");
      setEnviando(false);
    }
  }

  async function sair() {
    await api("/logout", { method: "POST" }).catch(() => undefined);
    onLeave();
  }

  return (
    <main className="entrada">
      <form className="cartao" onSubmit={aceitar}>
        <BotaoTema />
        <Wordmark />
        <h1>Termos e privacidade</h1>
        <p className="linha">
          Para continuar, aceite a versão {VERSAO_TERMOS} dos{" "}
          <a href="/termos" onClick={(event) => abrir(event, "/termos", onAbrir)}>termos de uso</a>
          {" "}e da{" "}
          <a href="/privacidade" onClick={(event) => abrir(event, "/privacidade", onAbrir)}>política de privacidade</a>.
        </p>
        {erro ? <p className="erro">{erro}</p> : null}
        <button type="submit" disabled={enviando} aria-busy={enviando}>
          {enviando ? <Esqueleto className="esqueleto-no-botao" /> : "Aceitar e continuar"}
        </button>
        <button type="button" className="texto" onClick={() => setApagando(true)}>
          Apagar conta
        </button>
        <button type="button" className="texto" onClick={sair}>
          Sair
        </button>
      </form>
      {apagando ? <PainelApagar onFechar={() => setApagando(false)} onApagada={onLeave} /> : null}
    </main>
  );
}

export function PainelApagar({ onFechar, onApagada }: { onFechar: () => void; onApagada: () => void }) {
  const [senha, setSenha] = useState("");
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(false);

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
    <div className="painel" role="presentation" onClick={enviando ? undefined : onFechar}>
      <form
        className="painel-cartao"
        role="dialog"
        aria-labelledby="apagar-titulo"
        onSubmit={confirmar}
        onClick={(event) => event.stopPropagation()}
      >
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
          <button type="button" className="secundario" disabled={enviando} onClick={onFechar}>Cancelar</button>
        </div>
      </form>
    </div>
  );
}

function Links({ onAbrir }: { onAbrir: (path: string) => void }) {
  return (
    <nav>
      <a href="/mcp" onClick={(event) => abrir(event, "/mcp", onAbrir)}>Conectar</a>
      <a href="/termos" onClick={(event) => abrir(event, "/termos", onAbrir)}>Termos</a>
      <a href="/privacidade" onClick={(event) => abrir(event, "/privacidade", onAbrir)}>Privacidade</a>
    </nav>
  );
}

function abrir(event: { preventDefault: () => void }, path: string, onAbrir: (path: string) => void) {
  event.preventDefault();
  onAbrir(path);
}
