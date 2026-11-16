import { CONTATO, Documento, VERSAO_TERMOS } from "./Documentos";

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
        No plano Escritório, o titular vê o e-mail de quem convidou e de quem é membro, e quantas mensagens cada pessoa enviou no período. O titular não lê as conversas dos membros.
      </p>
      <h2>Quem recebe</h2>
      <p>
        A conta, as conversas e os registros de uso ficam na Amazon Web Services, na região us-east-1.
        A pergunta segue para o Amazon Bedrock, na mesma região, para gerar a resposta quando a leitura da frase não resolve a consulta.
        O pagamento fica com o Stripe, que recebe o e-mail e os identificadores da assinatura.
        A consulta também chega à página pública do tribunal escolhido.
      </p>
      <h2>Medição</h2>
      <p>
        Em jurisbusca.com.br e em www.jurisbusca.com.br o site usa o Google Consent Mode. Medição e publicidade começam negadas.
        Só depois de Aceitar, ou de ligar Medição em Personalizar, o Google Tag Manager, contêiner <code>GTM-PGVPMXHG</code>, mede o uso e pode gravar um cookie.
        O Google recebe o endereço da página aberta. A pergunta da pesquisa não entra nessa medição. Recusar, ou deixar Medição desligada, mantém essa medição bloqueada.
        A escolha fica no navegador e pode ser mudada pelo link Cookies no rodapé.
      </p>
      <p>
        O próprio JurisBusca conta, por dia, as visitas à página inicial e os cliques em Começar, Entrar e Planos, com o canal de origem da visita, como Google ou Instagram.
        Essa contagem não usa cookie e não guarda IP, e-mail nem qualquer dado de quem visitou. Cada contador some depois de um ano.
      </p>
      <h2>Publicidade</h2>
      <p>
        O Google AdSense, conta <code>ca-pub-7785538630070819</code>, só carrega depois de Aceitar, ou de ligar Publicidade em Personalizar.
        O Google recebe o endereço da página aberta e pode gravar um cookie para medir a exibição e escolher o anúncio.
        O arquivo <code>ads.txt</code> na raiz publica essa conta. Recusar, ou deixar Publicidade desligada, não carrega o AdSense.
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
