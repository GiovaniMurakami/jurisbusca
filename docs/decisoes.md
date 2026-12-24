# Decisões

O JurisBusca pesquisa jurisprudência publicada de segundo grau. O registro abaixo é o que o código já cumpre. `docs/arquitetura.md` descreve o caminho de uma consulta.

## O que a pesquisa é

A resposta cita o que o tribunal publicou. Não é parecer, não estima chance de êxito e não diz como um caso deve ser julgado. O pacote R `tjsp` não entra em execução. A busca fala direto com o tribunal.

Sem tribunal na pergunta, a busca é o TJSP. TJAC, TJAL, TJAM e TJMS usam o e-SAJ de cada estado. TJBA, TJDFT, TJES, TJPA e TJSC usam a consulta pública da corte. Os TRTs, da 1ª à 24ª Região, entram pela consulta pública da jurisprudência nacional da Justiça do Trabalho, filtrada para a região. A página do próprio TRT pede captcha e não recebe a consulta automática. O seletor separa os tribunais de justiça e os regionais do trabalho. As outras siglas estaduais aparecem no seletor, e a resposta explica o limite da página: captcha, recusa ou leitura ainda não disponível.

Cada corte com leitura tem a própria ferramenta, no formato `tjsp-cjsg___buscar_` e a sigla. O Nova Pro desta conta quebra nesse nome, porque ele contém `___`. O modelo no ar é o Nova Lite, `us.amazon.nova-2-lite-v1:0`.

## Como a busca filtra

O tema vai no campo `ementa`, com duas a quatro palavras. Ou e não ditos na frase viram OU e NÃO na ementa, e o e-SAJ aplica esses operadores. O campo `livre` é uma expressão literal. Sinônimos ficam desligados. Uma ementa só permanece se repetir os termos da busca. No TRT, quando a ementa oficial não repete o termo e o acórdão repete, a citação leva a ementa oficial inteira e um trecho do acórdão.

A busca pede uma página por vez, no máximo três. No e-SAJ são vinte decisões por página. No TRT e no TJSC, dez. A resposta leva as decisões desta página. Um recorte novo volta à página 1. Se a página consultada não tiver decisão e o total for maior que zero, a resposta usa a primeira página. Se o total passa de 40, a primeira frase diz que a busca é ampla, informa o total e sugere termos mais específicos tirados das ementas. A resposta pede um recorte: período, classe ou uma expressão mais específica. O número que a resposta diz ter encontrado é o campo `total`. Não é a quantidade de decisões dessa página. Se o modelo contar só a página, ou se a geração estourar o limite, a função monta a resposta com o total, as decisões desta página e o fechamento.

Datas vão no formato `DD/MM/AAAA`, as duas juntas. No TJSP elas filtram a data do julgamento. No TRT e no TJES elas filtram a data de juntada, e a data mostrada no TJES é a de juntada. No TJSC o período filtra a data da decisão. No TJPA o período filtra a data do julgamento. No TJDFT só entra um dia, com inicio e fim iguais; um intervalo não entra e a resposta avisa.

No TJSP, `classe` aceita o nome, como Apelação Criminal, e a busca troca pelo código do e-SAJ. Qualquer classe, ou menos, exceto ou sem uma classe, não manda esse código: a amostra deixa a classe citada de fora e o total do tribunal continua o de todas as classes. Assunto, órgão e comarca por código também só existem nessa ferramenta. Nas outras, esses códigos ficam vazios. O nome da câmara, da comarca ou do relator, quando não há código, vai na ementa.

A primeira página do e-SAJ sai na hora, e a das outras cortes estaduais também. A pausa de um segundo fica antes da página 2 e de novo antes da página 3. Se a ligação cai antes de qualquer resposta, a busca espera um segundo e tenta a mesma consulta mais uma vez. A consulta do TRT também espera um segundo. Uma demora do e-SAJ não dispara essa segunda tentativa, para a página receber a resposta dentro da espera. O User-Agent leva `TJSP_CONTACT`. Em produção esse contato saía como `consulta-pontual`, porque o deploy não passava o valor e a função de chat, que faz a maior parte das buscas, nem recebia a variável. Agora as duas funções recebem o contato da variável `TJSP_CONTACT` do Environment, ou o endereço do site. No TRT ele segue o formato de um navegador, porque o portal recusa os outros. A função de busca reserva duas execuções ao mesmo tempo.

Quando um tribunal limita (429), recusa (403) ou pede captcha, cada pessoa tentando de novo parece insistência do mesmo endereço. A busca grava `PAUSA#` com a sigla e, por 10 minutos, responde que a leitura daquela corte está em pausa, sem ir ao tribunal. Os TRTs saem do mesmo portal e pausam juntos. Uma demora não pausa. Uma corte que já está fora da leitura por captcha, como o TJMG, também não, para não disparar o alarme a cada escolha no seletor. Sem tabela, ou com a tabela fora do ar, a busca segue sem pausa. Cada pausa grava a métrica `Bloqueios` com o estágio e o tribunal. O alarme dispara com uma pausa em 5 minutos e avisa no tópico `Alertas`, com o e-mail da variável `ALERTA_EMAIL`.

## A mensagem seguinte

A mensagem seguinte continua a mesma consulta. O recorte mantém a ementa, a classe e os demais filtros, e muda só o que a pessoa pediu. A ementa da busca fica como está, mesmo com mais de quatro palavras.

Semana passada, mês passado, ontem, hoje, um ano e um intervalo de datas são período. Entram em `inicio` e `fim`. Não viram texto de ementa nem de `livre`. Um ano, sem um número, vai da mesma data no ano anterior até hoje. Em 2024 substitui o período já usado e vai de 01/01 a 31/12. Primeiro de setembro, ou 1º de setembro, é só esse dia, com o ano dito na frase. A conversa tem duas etapas. Na primeira, a função monta o filtro e responde com o que já entendeu: tribunal, tema, período e classe. Não há julgado. Pergunta só o que ainda está em aberto. Tira esse intervalo, sem período e um mês dito na frase atualizam esse filtro. A pesquisa começa quando a frase já traz o tema e o período, quando a pessoa pede para pesquisar, ou quando aceita o filtro. Uma data sozinha, sem tema anterior, continua buscando esse dia. Depois da primeira pesquisa, o recorte seguinte busca de novo. A ementa dessa busca é a última que a pessoa nomeou no fio, não o termo gravado na última consulta. Se a frase disser o termo, a ementa passa a ser só esse termo. Sem filtro de data, ignora a data, sem período, tira a data, tira esse intervalo ou qualquer data tira o período e mantém o tema. Um mês dito sem ano, como fevereiro depois de janeiro de 2026, usa o ano que já está no fio. Quando a função lê esse período ou esse termo, ela mesma faz a busca e escreve a resposta. A função grava os filtros da última ferramenta na conversa e os recoloca na mensagem seguinte, junto com a data de hoje em `America/Sao_Paulo`. O texto que a pessoa escreveu continua o que aparece na bolha. A mensagem que segue para o agente leva o fio inteiro, da primeira até a anterior: o que a pessoa escreveu e a linha da consulta, sem reenviar a ementa do julgado. Uma narrativa ou uma referência ao tema, como esse tema, mantém a ementa da última busca. Uma consulta nova só começa quando o assunto muda.

A memória do agente é o `harnessSessionId` da conversa, enviado como `runtimeSessionId`. Esse id permanece na conversa. Se a ferramenta já devolveu as decisões, mesmo com o JSON cortado ou a geração no teto de tokens, a função monta a resposta com o total, as ementas desta página e o fechamento, e a sessão permanece. Se a ferramenta não chegou, a função troca o id e tenta a mesma pergunta mais uma vez. A tentativa que falha não entra no histórico. A mensagem seguinte não abre outra sessão e não reenvia as ementas já citadas.

## Por que a função lê a frase

O modelo, com a instrução de repetir o período, manteve a semana já usada e colocou 2024 dentro da ementa. Na tentativa seguinte escreveu a chamada da ferramenta em prosa e disse que a consulta tinha zero julgados. A mesma busca no e-SAJ, embriaguez de 01/01/2024 a 31/12/2024, encontrou 2.005. Uma frase com período ou termo claro passa a ser lida pela função, que faz a busca e escreve a resposta. Petição e pergunta aberta continuam com o modelo. "E o que diz sobre dano moral?", depois de um tema, troca a ementa, mantém o período e a função faz a busca. "Por que a busca deu isso?" continua com o modelo. "Também" seguido de um termo acrescenta esse termo à ementa.

"Primeiro de setembro de 2019" é o dia 01/09/2019. Ler "primeiro" como ementa e setembro como o mês inteiro citou embargos de declaração. A ementa é a última que a pessoa nomeou no fio, mesmo quando o filtro gravado na última busca ficou com a palavra errada. Uma frase que só diz a data, sem tema anterior, busca esse dia e não inventa ementa. O nome de uma classe no fio, como Apelação Criminal, é classe.

O manual do TJSP descreve E, OU, NÃO, aspas, `*` e `?` na pesquisa livre. Os mesmos operadores no campo `dados.buscaEmenta` mudam o total: embriaguez encontrou 28.378, embriaguez NÃO volante encontrou 8.057, e embriaguez OU direção encontrou 57.910. A mesma frase com NÃO na pesquisa livre encontrou 39.104, porque esse campo percorre o acórdão inteiro. A frase da pessoa vai na ementa. O E é o padrão quando as palavras vêm juntas. "Não, eu quero" e "não quero" continuam uma correção. "Não whatsapp", depois de um tema, acrescenta NÃO e a data seguinte mantém a expressão. "Menos whatsapp" vira NÃO, porque whatsapp não é classe. "Menos apelação cível" não vai como NÃO: o formulário só recebe os códigos de classe que entram na busca. A amostra, em até três páginas, deixa essa classe de fora. O total continua o de todas as classes. Na conta, esse total ficou em 310 e a amostra trouxe agravo e embargos. No dia 01/09/2019, as páginas lidas dessa expressão eram Apelação Cível.

Um tema novo substitui o anterior. "Dano moral ou dano material", depois de "danos morais" em 2024, encontrou 46.033. "Danos morais" no mesmo ano encontrou 155.250. O singular é outra consulta.

A palavra depois de NÃO não precisa aparecer na ementa para a decisão permanecer. Com OU, basta um dos termos. Sem isso, o tribunal devolve a decisão e o filtro local a descarta.

Trinta e sete julgados ocupam as páginas 1 e 2. O modelo avançou sozinho até a página 3, o total continuou 37 e a lista veio vazia. A sessão do harness ainda lembra o número da página. A função, depois da ferramenta, refaz a busca na página 1, salvo quando a pessoa pede a próxima. Uma página pedida, vazia, com total maior que zero, também usa a primeira.

Enquanto uma busca está no ar, Nova conversa precisa abrir o fio vazio. O texto que ainda não foi enviado permanece no compositor. O pedido que já saiu continua: a conversa entra na lista na hora, com esse texto, e a resposta completa o item. Se o envio falha depois que a pessoa já saiu do fio, o texto volta para o compositor. Arquivar, restaurar e apagar tiram o item da lista na hora e mostram um aviso com Desfazer, também em ⌘Z ou Ctrl+Z fora de um campo. O apagar espera o aviso fechar para mandar o `DELETE`; se a página fecha antes, o pedido sai com `keepalive`, e Sair espera esses pedidos antes do logout. Segurar para apagar saiu: o desfazer cobre o toque por engano. No plano, os botões do rodapé ocupam a largura do painel. Sair abre a página pública. Uma sessão que expira abre `/entrar`.

A suíte importa o `botocore`. Instalar só o extra `dev` interrompe o deploy antes da stack. O workflow instala `dev` e `aws`.

## O que a resposta contém

Cada decisão citada leva processo, classe, órgão, data, ementa e o campo `link` inteiro. O modelo escreve a citação curta, numa linha que começa com `Processo:`, e não escreve nem resume a ementa. A função cola, logo depois dessa linha, o texto inteiro que a ferramenta devolveu. A página mostra essa ementa por completo. Se o modelo não escrever a ementa, a função ainda coloca o texto inteiro da ferramenta, junto do processo. A ementa oficial não é omitida. A geração do modelo para em 2048 tokens. O teto do harness continua em 24000, para a ementa da ferramenta caber no retorno.

O site corta a espera por volta de 30 segundos. A resposta precisa voltar antes disso. Copiar cinco ementas na geração passava desse tempo e a página recebia 504, mesmo com a função ainda trabalhando.

No e-SAJ o link é `getArquivo.do` do host daquele tribunal, com `cdAcordao`, `cdForo` e `casChecked=true`. Sem `cdForo`, o e-SAJ diz que não conseguiu exibir a decisão. No TRT o link é a consulta do processo no PJe da região. Nas outras cortes o link é a URL que a ferramenta devolveu. O endereço não é encurtado e o host não é trocado.

Quando a resposta traz decisões, a conversa continua. O texto abaixo é o fechamento. Ele fica depois da última decisão, fora da ementa:

```text
Próximos passos

Caso queira explorar mais julgados ou refinar a busca, dá para ajustar o recorte e manter o tema.

- Período: datas de início e fim do julgamento.
- Classe: o tipo de processo, como uma apelação.
- Expressão mais específica: um termo mais estreito da ementa.

Se precisar de outro recorte, é só dizer.
```

Antes das decisões, uma linha diz a consulta que valeu: tribunal, ementa, período, classe e página. Se a ementa mudou só no singular ou no plural, a frase diz que são consultas diferentes. No TJDFT, um intervalo pedido não entra e a resposta avisa. No TRT e no TJES a data é a de juntada. No TJPA o período é o do julgamento. Cada decisão traz o relator. Na busca ampla a página mostra o total, os próximos passos e uma decisão; as outras ficam fechadas, com a ementa inteira ao abrir. A página seguinte é o botão Ver mais, até a página 3. Período, classe e expressão enviam o recorte. A partir da segunda resposta com decisões, o fechamento fica com o título e as três sugestões.

Quando a ferramenta devolve decisões, a função escreve a resposta a partir delas: o total, as decisões desta página, a ementa inteira e esse fechamento. O texto do modelo não entra. A sugestão de cada linha sai do ano, da classe ou de um termo da ementa. Comarca e órgão julgador não entram no fechamento, porque a consulta não recorta por esses códigos. Se o título `Próximos passos` já está na resposta, ele fica como foi escrito e ninguém grava um segundo bloco. Se o modelo encerrar na última decisão e a ferramenta não trouxe decisões, `incluir_ementas` grava o texto. A página, em `prepararResposta`, também o coloca quando a resposta já gravada cita um processo e não tem o título. Uma consulta sem decisão não ganha esse fechamento. A frase diz que não encontrou julgados e que dá para ampliar o período, pedir qualquer classe ou usar um termo mais curto. Se o total é maior que zero e nenhuma ementa da página repete o termo, a frase diz esse total e que esta página não repete o termo. Quando a amostra deixou uma classe de fora, a frase diz que dá para pedir outra classe ou qualquer classe. A página mostra Pesquisar assim quando o filtro já pode ser buscado, e Sem período ou Qualquer classe quando não há julgado. Esses botões enviam o recorte; não inventam decisão.

Não tire o bloco para encurtar a resposta e não o esconda dentro da ementa. A frase não vira uma pergunta aberta. O recorte seguinte continua a mesma consulta.

`tests/test_fechamento.py` trava esse texto na função, na página, no prompt e no aviso da busca ampla. `pytest` não chama a API. `pytest -m e2e` fala com a função de chat de homologação, em `https://dmi5slbphzus6s5i6euxu5cpxa0eltlo.lambda-url.us-east-1.on.aws/`. O e2e lê `ASSESSOR_E2E_EMAIL` e `ASSESSOR_E2E_SENHA` do ambiente ou do `.env`. A senha não entra no repositório. Ele entra, abre uma conversa, pede um processo e confere o fechamento. No fim, apaga a conversa.

## Conta, sessão e assinatura

A sessão é o cookie `tjsp_sessao`, HttpOnly, `SameSite=Lax` e `Secure` fora do desenvolvimento local. O token não vai no JSON nem no `localStorage`. A função recusa origem fora da lista, corta o corpo em 100 KB e tira marcação HTML e byte nulo do texto.

Login e cadastro aceitam 60 tentativas em 15 minutos. Leitura, 120. Mutação, 72. Consulta ao agente, 48. O contador fica na tabela, em `RATE#`.

A mensagem só segue para o agente se a conta tem assinatura vigente e o aceite da versão vigente dos termos. Toda conta sem plano pago vigente, nem no Stripe, fica no plano Grátis: 10 mensagens por mês, sem a conexão com uma IA e sem anexar petição. Ele não passa pelo Stripe; `titular` grava `plano` `gratis` com `periodoFim` um mês adiante e renova no mesmo dia do mês. O painel cria links de cortesia, no item `PAINEL#CORTESIA`, com mensagens, validade e limite de cadastros. O link `/cortesia?token=` guarda o token e abre o cadastro, que mostra as mensagens (`GET /cortesia`) e manda o token em `POST /signup`; a conta nova grava `cortesia` e abre o primeiro mês do Grátis com as mensagens do link, uma vez só. Link vencido, desativado ou esgotado cadastra no Grátis comum. Uma assinatura paga substitui o Grátis, e uma assinatura ainda incompleta não o apaga. Com o Grátis vigente a função não consulta o Stripe sozinha, então a volta do checkout chama `POST /assinatura/sincronizar` até o plano pago chegar. Os planos à venda são o Entrada, R$ 39 por mês e 100 mensagens, lookup `jurisbusca_entrada`, com a conexão com uma IA e sem anexar petição; o Profissional, R$ 99 por mês e 400 mensagens, lookup `jurisbusca_profissional`; e o Escritório, R$ 89 por usuário por mês, de 3 a 50 usuários, com 350 mensagens por usuário somadas numa franquia só, lookup `jurisbusca_escritorio`. A quantidade do item da assinatura no Stripe é a de usuários. Pro, Premium e Teste saíram da venda e tiveram o preço arquivado; quem já assinou segue com o plano reconhecido. O Premium ilimitado saiu porque quem usa muito custaria mais que o preço; no Escritório a franquia cresce com os usuários. No Escritório, quem assina é o titular. O perfil dele guarda `usuarios`, a franquia somada e as `usadas` da equipe. O membro tem `escritorio` com o e-mail do titular, e o titular tem `MEMBRO#email`; a mensagem do membro conta nas `usadas` do titular enquanto o plano dele vale. O titular convida por e-mail em `POST /escritorio/convites`: o link `/convite?token=` vale 7 dias, ocupa uma vaga e só abre com a conta do e-mail convidado. A página guarda o token e aceita o convite quando a conta entra. O titular tira membros e convites em `DELETE /escritorio/membros` e muda a quantidade em `POST /escritorio/usuarios`; o Stripe cobra ou credita a diferença proporcional, e o webhook recalcula a franquia. O membro sai em `POST /escritorio/sair`. Apagar a conta do titular desfaz o escritório; apagar a de um membro tira ele do escritório. O titular não lê as conversas dos membros. O consumo do período fica em `USER#<quem paga>`/`CONSUMO#<periodoFim>`, com as mensagens por dia, por pessoa e por origem; um item por período dispensa zerar na renovação. O titular vê a contagem de cada membro atual, e quem saiu entra somado, sem o e-mail. Uma franquia ilimitada já gravada segue até a renovação. O checkout devolve para `/app`. O webhook é `POST /stripe/webhook`. As chaves do Stripe ficam no ambiente da função e não entram no repositório.

O plano Bypass não entra na lista nem no checkout. Ele só vale quando o item `PROFILE` traz `plano` `bypass`, `franquia` `ilimitado` e `periodoFim` no futuro. O Stripe não grava nem substitui esse plano.

O texto de uma petição segue uma vez para a consulta e não é gravado. O histórico guarda só a marca de anexo. Arquivar tira a conversa da lista e mantém o fio. Compartilhar grava um token, e a leitura pública devolve título e mensagens. Apagar a conversa apaga o token.

`POST /` é o caminho do MCP local e exige o mesmo cookie da página. Sem sessão a função responde 401 e não chama o agente. `POST /mcp` é o mesmo protocolo para uma IA em outra rede, sem processo local. No Claude do site a entrada é OAuth: a descoberta fica em `/.well-known` e o login em `/oauth/authorize`. Sem o aceite da versão vigente, essa página mostra os termos e a privacidade, grava o aceite e só então devolve o código. No Claude Code o conector entra com `claude mcp add --transport http` e o mesmo login abre em `/mcp`. Cursor, VS Code e ChatGPT entram pelo mesmo OAuth, com registro dinâmico ou documento de metadados do cliente. O Cursor registra três redirects de uma vez, um deles `cursor://`; o registro guarda os `https` e loopback e devolve só esses, em vez de recusar tudo. O VS Code volta por uma porta loopback qualquer, e a porta não precisa ser a registrada. O acesso vale 8 horas, renova por até 90 dias, usa a franquia da conta e sai quando a senha troca ou a conta é apagada. O token gerado na conta saiu: um passo a mais, uma credencial a mais para vazar, e nenhum cliente que dependesse dele. Os gerados antes valem até expirar. A ferramenta `consultar_jurisprudencia` manda a sigla no campo `tribunal`. Sem sigla, a busca é o TJSP.

A preferência de som pode ficar no `localStorage`. A corte escolhida no compositor fica na chave `jurisbusca-tribunal`. O tema fica em `jurisbusca-tema`.

## Página

`/` é a apresentação. `/entrar` cria a conta ou entra. `/app` é o chat. `/mcp` explica a conexão de uma IA. `/termos` e `/privacidade` são públicos. Uma conversa compartilhada abre em `/c/{token}`, sem conta.

O HTML inicial leva título, descrição, canonical e Open Graph da apresentação. A página troca esses campos em `/termos`, `/privacidade` e `/mcp`. `/entrar`, `/app`, `/c/{token}`, a confirmação e a redefinição ficam com `noindex`. Homologação também. `robots.txt` recusa esses caminhos e aponta o sitemap das quatro páginas públicas. O preview usa `og.png`. Em produção o Google Consent Mode começa com medição e publicidade negadas; o banner oferece Aceitar, Recusar e Personalizar, e a escolha fica em `jurisbusca-cookies`. O AdSense só sobe com publicidade aceita, com a conta em `ads.txt` e na política de privacidade.

No topo da apresentação ficam o nome, o link Planos e um único botão de conta: Entrar, ou Abrir conversas quando a pessoa já está na conta. O retrato do JurisBusca é o assistente robô. A página usa a versão de 144 px, com o BlurHash do retrato no fundo até a imagem chegar.

⌘K, ou Ctrl+K, abre os comandos: nova conversa, a pergunta, anexar, ditar, a conversa aberta, tribunal, abrir conversa, aparência, plano e sair. Tribunal, abrir conversa e aparência abrem um submenu ao lado. Enquanto o ponteiro atravessa outras linhas a caminho do submenu, dentro do triângulo entre o ponteiro e a borda do submenu, o submenu espera 320 ms antes de trocar. No celular o submenu substitui a lista. ⌘⇧O abre uma conversa nova e a barra `/` vai para a pergunta. As dicas de tecla só aparecem com ponteiro fino.

A troca de página e de conversa passa por uma view transition. A lista lateral não: um nome de transição em cada item fazia os itens saírem do recorte da lista e passarem por cima do resto da tela. Ao trocar entre conversas e arquivadas, a lista entra com uma animação própria. Os links de documento com `data-prerender`, como Como conectar no plano, ficam pré-renderizados pelas Speculation Rules quando o ponteiro chega neles. O item da lista busca a conversa quando o ponteiro chega, antes do clique.

A espera mostra as etapas da consulta, com o tempo de cada uma, e um Cancelar. As etapas vêm de uma leitura curta e repetida, não de streaming: a função de chat responde de uma vez, e a leitura separada não muda esse contrato. O id do envio evita que a página mostre as etapas da mensagem anterior. Cancelar não interrompe a função, porque a Lambda não recebe o aviso; a página diz isso e mostra a resposta se ela for gravada.

A citação copiada e o selo Conferida saem do texto que a página já tem. O selo não consulta o tribunal de novo: confere o dígito do número CNJ (módulo 97), o ramo e o código do tribunal no número e o host do link. É uma conferência de forma, para pegar um número trocado ou um link de outro site, e não diz nada sobre o mérito da decisão.

Os termos da busca na ementa usam a Custom Highlight API, sem `<mark>` no texto, para a seleção e a cópia saírem limpas. Sem a API, o `<mark>` continua. A caixa da pergunta cresce com o texto por `field-sizing: content`. O seletor de tribunal usa `appearance: base-select` onde o navegador aceita. Apagar a conta abre num `<dialog>` modal com `closedby="any"`; a pilha de Esc das outras camadas ignora a tecla enquanto há um diálogo modal aberto. A barra da conversa mostra o progresso da leitura do fio por `animation-timeline`, a decisão que entra na vista sobe 12 px nos primeiros 160 px de rolagem, e o topo da apresentação ganha sombra ao rolar. Tudo isso fica dentro de `@supports` e desliga com movimento reduzido.

No celular a lista é uma gaveta que fecha arrastando para a esquerda; o plano e os comandos sobem de baixo e fecham arrastando a alça. O aviso sai arrastando para o lado. Esc e o voltar do Android fecham a camada de cima. Gaveta, painéis e avisos mudam por transição, e um toque no meio da animação volta do ponto em que ela estava. Os botões pequenos têm área de toque maior que o desenho, as bordas respeitam o entalhe e a barra de gestos, e os cantos usam superelipse onde o navegador desenha `corner-shape`.

## Código

O domínio não importa o DynamoDB nem o Stripe. A composição entrega o repositório. A função HTTP só encaminha para `executar`. Cada ação de conta, conversa e assinatura é uma classe com `criar` e `executar`, no próprio arquivo. `composicao/casos.py` reúne as três composições.

## Publicação

A região é `us-east-1`. A conta AWS é `164704185653`. Pull request em `production` ou `homolog` só roda a suíte. Push em `homolog` publica a stack de homologação. Push em `production` publica a de produção e o site no Amplify.

Os nomes físicos de produção não levam sufixo. Homologação usa o sufixo `homolog` na função, na tabela, no gateway e no harness, e não cria a avaliação online. A avaliação de produção é o avaliador `CitacaoFiel` e a configuração `TjspQualidade`, numa amostra de 10%. `scripts/recommend.py` pede uma sugestão e não aplica o texto.

O site de produção é `https://www.jurisbusca.com.br` e acompanha a branch `production`. A página em `jurisbusca.com.br` e em `www` chama `https://api.jurisbusca.com.br`. Homologação fica em `https://homolog.jurisbusca.com.br`, na branch `homolog`, e chama `https://homologapi.jurisbusca.com.br`. No endereço antigo do Amplify a página continua em `/api` e `/homolog-api`. A regra `/api/<*>` encaminha para a função de chat de produção e `/homolog-api/<*>` para a de homologação. As duas tiram o prefixo.

O deploy pelo Actions repete o `cdk deploy`. Não muda modelo, teto de tokens nem prompt. No commit que criou os workflows, a URL da função de chat passou a aceitar só as origens do site e do localhost, com credencial, e o pacote da função passou a levar o pacote `tjsp_cjsg` inteiro. Sem `--context contact`, o User-Agent da busca fica `consulta-pontual`.

A release `v0.4.0` está em `production`. Ela publica o começo da conversa com tema e período, o botão para pesquisar o filtro já montado, e o recorte quando a consulta não encontra julgado. O cadastro exige o aceite dos termos vigentes. O plano Teste inclui 15 mensagens no período. A `v0.3.0` publica a leitura do período, do OU, do NÃO e da classe deixada de fora, e a volta para a primeira página quando a pessoa não pediu outra. A `v0.2.0` limitou a geração a 2048 tokens, separou as stacks e acrescentou arquivar, compartilhar e o seletor das cortes.

## Conta, termos e franquia

O cadastro grava a versão dos termos e a data do aceite, e só abre a sessão depois que a pessoa confirma o e-mail. O link sai pela SES, de `noreply@jurisbusca.com.br`. Esqueci a senha manda outro link, troca o hash e encerra as sessões abertas. Sem o aceite a conta nova não abre, e a conta antiga não envia mensagem nem inicia outro pagamento. Apagar a conta não depende de aceite novo: a senha confere, o cliente sai do Stripe, e somem as conversas, os links e as sessões. Uma sessão antiga, aberta antes do ponteiro na conta, deixa de valer porque o perfil já não existe.

O plano Teste passa a incluir 15 mensagens no período. Quem já tem `franquia` `ilimitado` no período corrente segue assim até a renovação. A tabela ganha recuperação pontual. Em produção ela permanece se a stack for removida.

O contato do responsável é `giovani.murakami@outlook.com`. A versão vigente dos textos é `2026-10-27`.
