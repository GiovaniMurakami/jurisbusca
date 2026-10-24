# Contexto para assistentes

O Assessor pesquisa jurisprudência publicada de segundo grau. Sem tribunal na pergunta, a busca é o TJSP. O mesmo cliente lê o e-SAJ do TJAC, do TJAL, do TJAM e do TJMS. TJBA, TJDFT, TJES, TJPA e TJSC têm leitura da consulta pública de cada corte. As outras siglas estaduais entram no seletor e a busca explica o limite da página: captcha, recusa ou leitura ainda não disponível. O TRT-15 entra pela consulta pública da jurisprudência nacional da Justiça do Trabalho, filtrada para esse tribunal; a página do TRT-15 exige captcha e não recebe a consulta automática. Isto é pesquisa do que o tribunal publicou. Não é parecer, não estima chance de êxito e não diz como um caso deve ser julgado.

O pacote R `tjsp` não entra em execução. A busca fala direto com o tribunal.

## Onde está cada coisa

A consulta segue a mesma separação do campeonato: domínio, casos de uso, infraestrutura e composição. O caso de uso não importa o DynamoDB nem o Stripe. A composição entrega o repositório. A função HTTP só encaminha.

- `src/tjsp_cjsg/dominio/` tem as cortes, o catálogo de planos, os erros e os protocolos da tabela e do pagamento.
- `src/tjsp_cjsg/casos_de_uso/` tem conta, conversa e assinatura. Cada ação é uma classe com `criar` e `executar`, no próprio arquivo.
- `src/tjsp_cjsg/infra/` tem o DynamoDB, a leitura dos tribunais, as duas Lambdas e o MCP.
- `src/tjsp_cjsg/composicao/` monta os casos de uso: `conta.py`, `conversa.py` e `assinatura.py`. `casos.py` reúne os três.
- `src/tjsp_cjsg/handler.py` é a Lambda que o Gateway chama. `chat.py` é a Lambda da página. Os dois só encaminham.
- `agent/system_prompt.txt` é a instrução do harness.
- A avaliação online fica na stack: avaliador `CitacaoFiel` e configuração `TjspQualidade`, amostra de 10%. `scripts/recommend.py` pede a otimização e não aplica o texto.
- `scripts/criar_plano_stripe.py` cria o preço na conta.
- `web/` é o site. A página pública fica em `/`. A aplicação fica em `/entrar` e `/app`. Uma conversa compartilhada abre em `/c/{token}`, sem conta.
- `src/tjsp_cjsg/mcp_server.py` é o servidor MCP local. A skill está em `.claude/skills/tjsp-jurisprudencia/`.
- `openapi.yaml` descreve a API HTTP. `docs/arquitetura.md` descreve o caminho de uma consulta.

## Regras que o código já cumpre

A busca pede uma página por vez, no máximo três. No e-SAJ são vinte decisões por página; no TRT-15, dez. A resposta leva no máximo cinco decisões. Se o total passa de 40, ela pede um recorte. O número dito como quantidade encontrada é o campo `total`. O tema vai no campo `ementa`, com duas a quatro palavras. O campo `livre` é para uma expressão literal. Sinônimos ficam desligados. Uma ementa só permanece se repetir os termos da busca. Um recorte na mesma conversa mantém a ementa e a classe já usadas e acrescenta o filtro novo. Semana passada, mês passado, um ano e um intervalo de datas entram como período, não como ementa nova. Em 2024 substitui o período anterior, de 01/01 a 31/12, e não entra na ementa. Primeiro de setembro, ou 1º de setembro, é o dia 01/09, com o ano dito na frase. A ementa é a última que a pessoa nomeou no fio, não o termo da última busca. Se a frase disser o termo, a ementa passa a ser só esse termo. A função lê esse período ou esse termo, faz a busca e escreve a resposta. O campo `classe` aceita o nome da classe no TJSP; a busca troca pelo código do e-SAJ. Nos outros tribunais o código de classe, assunto, órgão e comarca fica vazio.

Cada decisão citada leva processo, classe, órgão, data, ementa e o campo `link` inteiro. O modelo não escreve a ementa e não resume o que a ferramenta devolveu. A geração para em 2048 tokens. A função cola o texto inteiro logo depois da linha do processo daquela decisão. A página mostra essa ementa por completo. Se o modelo não a escrever, a função coloca o texto inteiro da ferramenta. A ementa oficial não é omitida. No e-SAJ o link é `getArquivo.do` do host daquele tribunal, com `cdAcordao`, `cdForo` e `casChecked=true`. Sem `cdForo`, o e-SAJ diz que não conseguiu exibir a decisão. No TRT-15 o link é a consulta do processo no PJe.

Antes das decisões, a resposta conta a consulta: o campo `total` é a quantidade encontrada, não o número de decisões desta página. Os termos e os filtros entram no mesmo parágrafo. Se a busca passa de 40, a primeira frase diz que a busca é ampla, informa o total e sugere termos mais específicos. As decisões listadas são uma amostra. O link fica na mesma linha do rótulo, `Link:` e o endereço, e a página mostra `Abrir acórdão` nesse mesmo campo. Quando a resposta traz decisões, ela continua a conversa no tom de quem ajuda a refinar a busca. O título é Próximos passos, seguido de "Caso queira explorar mais julgados ou refinar a busca, dá para ajustar o recorte e manter o tema." e das linhas - Período, - Classe e - Expressão mais específica, cada uma com uma sugestão concreta. Comarca e órgão julgador não entram nesse fechamento. Fecha com "Se precisar de outro recorte, é só dizer." Quando a ferramenta devolve decisões, a função escreve a resposta a partir delas e o texto do modelo não entra. Se o título já está na resposta, ele fica como foi escrito. Não tire esse bloco para encurtar a resposta e não o esconda dentro da ementa.

A sessão da pessoa é o cookie `tjsp_sessao`, HttpOnly, `SameSite=Lax` e `Secure` fora do desenvolvimento local. O token não vai no JSON nem no `localStorage`. A função manda os cabeçalhos do Helmet, recusa origem fora da lista, corta o corpo em 100 KB e tira marcação HTML e byte nulo do texto. Login e cadastro aceitam 60 tentativas em 15 minutos; leitura, 120; mutação, 72; consulta ao agente, 48. O contador fica na tabela, em `RATE#`. A preferência de som pode ficar no `localStorage`. A corte escolhida no compositor fica na chave `assessor-tribunal`. O texto de uma petição segue uma vez para a consulta e não é gravado; o histórico guarda só a marca de anexo. Arquivar tira a conversa da lista e mantém o fio. Compartilhar grava um token e a leitura pública devolve título e mensagens. Apagar a conversa apaga o token.

`POST /` exige o cookie `tjsp_sessao`, o mesmo da página. É o caminho do MCP. Sem sessão a função responde 401 e não chama o agente.

A mensagem só segue para o agente se a conta tem assinatura vigente. O plano publicado é o Teste: R$ 1 por mês, mensagens ilimitadas, lookup `assessor_teste` na conta Stripe do Assessor. O checkout devolve para `/app`. O webhook é `POST /stripe/webhook`. `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET` e `STRIPE_PRICE_TESTE` ficam no ambiente da função e não entram no repositório. O plano Bypass não entra na lista nem no checkout. Ele só vale quando o item `PROFILE` traz `plano` `bypass`, `franquia` `ilimitado` e `periodoFim` no futuro. O Stripe não grava nem substitui esse plano.

A memória do agente é o `harnessSessionId` da conversa, enviado como `runtimeSessionId`. Se a ferramenta já devolveu as decisões, a função monta a resposta e a sessão permanece. Se a ferramenta não chegou, esse id troca, a mesma pergunta é tentada mais uma vez, e a tentativa que falha não entra no histórico.

A primeira página do e-SAJ sai na hora. A pausa de um segundo fica antes da página 2 e de novo antes da página 3. Se a ligação cai antes de qualquer resposta, a busca espera um segundo e tenta a mesma consulta mais uma vez. A consulta do TRT-15 também espera um segundo. O User-Agent leva `TJSP_CONTACT`. No TRT-15 ele segue o formato de um navegador, porque o portal recusa os outros.

## Modelo e deploy

A região é `us-east-1`. O modelo no ar é `us.amazon.nova-2-lite-v1:0`, com geração limitada a 2048 tokens. O teto do harness continua em 24000, para a ementa da ferramenta caber no retorno. O Nova Pro desta conta quebra no nome da ferramenta, que contém `___`. Cada ferramenta do gateway continua nesse formato, `tjsp-cjsg___buscar_` e a sigla. A conta AWS é `164704185653`. Dentro de `infra/`, com o profile `default`, `npx aws-cdk deploy TjspJurisprudencia` publica produção e `npx aws-cdk deploy TjspJurisprudenciaHomolog` publica homologação. O GitHub Actions faz o mesmo depois dos testes: pull request em `main` ou `homolog` só roda a suíte; push em `homolog` publica a stack de homologação; push em `main` publica a de produção. Os Environments são `homolog` e `production`. Cada um assume o papel `github-actions-tjsp-homolog` ou `github-actions-tjsp-production` e lê `STRIPE_SECRET_KEY` e `STRIPE_PRICE_TESTE`. O site continua no Amplify, no push da mesma branch. Os nomes físicos de produção não levam sufixo. Homologação usa o sufixo `homolog` na função, na tabela, no gateway e no harness, e não cria a avaliação online.

O site de produção é `https://main.d34vbamn1fgnay.amplifyapp.com` e acompanha a branch `main`. Homologação fica em `https://homolog.d34vbamn1fgnay.amplifyapp.com`, na branch `homolog` do mesmo app. Essa branch define `VITE_API_BASE=/homolog-api`. A regra `/api/<*>` encaminha para a função de chat de produção e `/homolog-api/<*>` para a de homologação. As duas tiram o prefixo.

## Verificação

`pytest` na raiz não chama a API. `pytest -m e2e` fala com a função de chat de homologação e confere o fechamento da conversa. As credenciais são `ASSESSOR_E2E_EMAIL` e `ASSESSOR_E2E_SENHA`, no ambiente ou no `.env`, e não entram no repositório. `npm run build` em `web/`. Mudança visível no site pede o fluxo no navegador: entrar, enviar, ver a bolha sair e a resposta chegar, e abrir um link de acórdão.