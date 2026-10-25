# Pendências

O que a aplicação ainda não faz. Conta, sessão, confirmação de e-mail, senha, termos, Stripe, franquia, conversa, anexo, ditado, arquivar, compartilhar e apagar já estão no código. `docs/decisoes.md` registra o que a pesquisa já cumpre.

## SEO

`web/index.html` tem `lang="pt-BR"`, título, descrição e favicon. Título e descrição falam só do TJSP. A página pública já anuncia as outras cortes e os TRTs.

O site é uma SPA. `/`, `/termos`, `/privacidade`, `/entrar` e `/c/{token}` entregam o mesmo HTML. O título não muda por rota. Não há `robots.txt`, sitemap, canonical, Open Graph nem dado estruturado. O preview de WhatsApp e LinkedIn lê o HTML inicial e não espera o React.

- Título, descrição e canonical por rota pública: `/`, `/termos` e `/privacidade`.
- `noindex` em `/entrar`, `/app` e `/c/{token}`. O link compartilhado é a leitura de um fio.
- `robots.txt` e um sitemap só com as três URLs públicas.
- Open Graph no HTML inicial: título, descrição e imagem.
- Descrição alinhada ao que a landing já diz: segundo grau, e-SAJ, TJBA, TJDFT, TJES, TJPA, TJSC e os TRTs da 1ª à 24ª Região.
- Página pública por tribunal, com HTML no primeiro byte. Uma landing única, montada no cliente, não entra na busca por corte ou por tema.

## Analytics

Não há medição de página, funil nem erro de produto. O CloudWatch vê a função. Não vê se a pessoa chegou na landing, criou a conta, pagou ou fez a primeira busca.

O funil, sem gravar o texto da consulta:

1. Vista da landing e clique em Entrar ou Começar.
2. Cadastro enviado e e-mail confirmado.
3. Checkout aberto e assinatura ativa. O webhook do Stripe é a fonte do pagamento. O navegador só marca que o checkout abriu.
4. Primeira mensagem, busca com decisão, busca vazia, busca ampla e falha da consulta.
5. Compartilhar, arquivar e a corte escolhida.

Analytics sem cookie evita banner de consentimento. Se entrar o Google Analytics, a política de privacidade precisa citar a ferramenta. O texto vigente não menciona medição.

## Segurança

A sessão, o cookie, a senha, o webhook do Stripe e o plano Bypass já seguram o que a avaliação olhou. Não há ponto em que um script da conversa rode no navegador: a página desenha texto, e o link do acórdão só aceita `https://`. O Bypass não entra pelo checkout nem pelo webhook. Estas são as folgas que ainda dá para fechar.

A franquia de 15 mensagens lê `usadas` e grava `usadas + 1` em dois passos. Vários envios ao mesmo tempo passam do teto e só depois incrementam. A concorrência reservada da função, 10, limita o estouro. O contador `RATE#` faz o mesmo get e put.

- Update condicional na franquia: gravar a mensagem só se `usadas` ainda for menor que o limite.
- O mesmo para `RATE#`: incrementar numa operação só e recusar quando passar do teto. Os tetos de hoje continuam: 60 no login e no cadastro, 120 na leitura, 72 na mutação, 48 na consulta, em 15 minutos.

O contador de IP usa `sourceIp`. Pelo CloudFront esse endereço é o da borda, não o de quem chamou. Quem entra por `api.jurisbusca.com.br` divide o balde com os outros na mesma borda: um volume alto trava login e cadastro de todo mundo ali. A URL crua da função continua pública, com autenticação nenhuma na frente. Por ela o `sourceIp` é o de quem chamou, e dá para trocar de rede. A conta logada não entra nesse balde: a consulta conta só o e-mail. Trocar o IP não passa das 48 consultas nem das 15 mensagens.

- Ler o IP do cabeçalho que o CloudFront grava, `CloudFront-Viewer-Address`, e só confiar nele quando a origem for o CloudFront. Na URL crua da função esse cabeçalho é de quem chamou e não serve de chave.
- Fechar a URL crua para o CloudFront, com IAM na função e a distribuição assinando o pedido. O WAF, se entrar, fica nessa distribuição. Sem isso ele não vê quem chama a URL direta.
- O webhook do Stripe fica fora do contador. A assinatura HMAC já recusa evento forjado. Um limite à parte só corta volume anônimo em `POST /stripe/webhook`.

O Helmet, inclusive `script-src 'self'`, vai na resposta JSON da função. O HTML do Amplify não publica Content-Security-Policy e `web/index.html` tem um script inline do tema. A lista de origens é uma só nas duas funções. Produção aceita `http://localhost` e `http://127.0.0.1` nas portas do Vite, e também `https://homolog.jurisbusca.com.br`. Uma página servida no localhost, na máquina de quem está logado, chama a API com o cookie. Homologação e `api.jurisbusca.com.br` são o mesmo site para o navegador, e o cookie é `SameSite=Lax`. Uma página em homologação, com a pessoa logada em produção, usa essa sessão.

- Content-Security-Policy no documento do site. O script do tema precisa sair do inline ou a política precisa autorizar esse trecho de propósito.
- Origens de desenvolvimento só fora de produção.
- Origem de homologação só na função de homologação. Produção fica com os hosts de produção.
- No texto da resposta, o `href` fica no host do tribunal. Hoje um link Markdown `https://` vira âncora. Isso não executa script. Numa frase escrita pelo modelo, a âncora pode apontar para outro site, e o link compartilhado mostra esse endereço.

O filtro que tira marcação do pedido roda uma vez. Uma tag partida pode se recompor e ficar gravada com cara de HTML. A página não interpreta HTML, então isso não executa. O que não pode entrar é `innerHTML` nesse texto.

A sessão vale 14 dias a partir do login. A função grava o `ttl` na abertura e recusa o cookie `tjsp_sessao` quando esse instante passa. O `Max-Age` do cookie é o mesmo, 1209600 segundos. O prazo não se renova a cada pedido. Também não há expiração por inatividade: um navegador deixado aberto num computador compartilhado segue na conta até o fim dos 14 dias, até sair, ou até a troca de senha, que encerra as sessões abertas. A confirmação de e-mail vale 24 horas e a redefinição de senha vale 1 hora. Os dois links são de uso único.

O link compartilhado não tem prazo. Vale até a conversa ou a conta ser apagada. Quem tem o endereço lê o título e as mensagens. Se o fio tiver número de processo ou tema de um caso, o vazamento do link permanece.

- Prazo no link compartilhado, ou revogação do token sem apagar a conversa.
- Expiração da sessão por inatividade, para o computador compartilhado não ficar logado os 14 dias inteiros.

O cadastro responde 409 quando o e-mail já existe. O login responde 403 pedindo confirmação quando a conta ainda não foi confirmada. As duas respostas mostram que o e-mail está cadastrado. Em produção o cadastro está fechado, então o 409 não sai por lá. O 403 continua. Esqueci a senha e o reenvio da confirmação respondem igual, exista a conta ou não.

- A mesma frase para e-mail novo e e-mail já cadastrado no cadastro, e para senha errada e conta ainda não confirmada no login.

A petição não entra na tabela, e a métrica da busca não grava o texto. O mesmo texto segue para o harness. Em produção o harness liga o traço unificado e o avaliador lê esses logs, numa amostra de 10%. A pergunta e o anexo podem ficar nesse traço, fora da conversa.

- Prazo do traço do harness. A pergunta e o anexo não permanecem além do que a conversa já guarda.

Não há lista das sessões abertas. Encerrar um aparelho pede a troca da senha, que derruba todas. A senha mínima tem 8 caracteres, sem conferência com vazamento conhecido. Não há segundo fator.

- Lista das sessões abertas e encerramento de uma, sem trocar a senha.
- Senha recusada quando consta de vazamento conhecido.
- Segundo fator na conta.

## Funcionalidades

O plano publicado é um só, o Teste.

- Cortes sem leitura. O seletor lista os tribunais de justiça. A consulta automática para nas que já têm leitor. Nas outras a resposta explica captcha ou recusa.
- Recorte fora do TJSP. Classe, assunto, órgão e comarca por código só valem no e-SAJ de São Paulo. No TJDFT o período é um dia.
- Saída para a peça. Dá para abrir o acórdão e compartilhar o fio. Não há exportação das citações em texto, PDF ou DOCX, nem recorte guardado para repetir.
- Aviso de julgado novo. Não há pesquisa salva nem alerta quando o tribunal publica decisão no mesmo tema.
- Conta de escritório. Uma pessoa, um e-mail, um plano. Sem assento, fatura do escritório nem portal para trocar o cartão. O que existe é cancelar a renovação.
- Conteúdo indexável. Não há página por corte nem exemplo de consulta. Sem isso, o ajuste do `index.html` não traz busca orgânica.
