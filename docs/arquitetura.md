# Arquitetura

Uma pergunta percorre quatro lugares. O navegador mostra a conversa. A função de chat guarda a conta e chama o agente. O agente decide os filtros e chama a busca. A busca lê uma página do e-SAJ.

O código da função separa as camadas. O domínio descreve plano, corte e o que a tabela precisa oferecer. O caso de uso decide a conta, a conversa e a assinatura, e recebe o repositório pronto. A infraestrutura lê o tribunal, grava no DynamoDB e fala com o Stripe. A composição monta essa ligação. A função HTTP não escolhe a regra: ela chama `executar`.

```text
navegador  /api  ou  api.jurisbusca.com.br
    →  função Chat
        →  AgentCore Harness
            →  Gateway  buscar_tjsp, buscar_tjac, …
                →  função Search
                    →  o site da ferramenta chamada
```

O MCP entra no mesmo agente por `POST /` e por `POST /mcp`. O primeiro pede o cookie e o processo local. O segundo é o endereço público do ambiente: `https://api.jurisbusca.com.br/mcp` em produção e `https://homologapi.jurisbusca.com.br/mcp` em homologação. Em qualquer cliente (Claude, Claude Code, ChatGPT, Cursor e VS Code) a pessoa entra por OAuth nesse ambiente, e a IA manda o `Authorization: Bearer` que recebeu no login. Não há processo na máquina de quem conecta. A ferramenta é `consultar_jurisprudencia`, com a sigla no campo `tribunal`. O site entra por `/conversations/{id}/messages`, com o mesmo cookie.

## O que fica gravado

A tabela `tjsp-jurisprudencia` usa `pk` e `sk`.

| Item | pk | sk | Conteúdo |
| --- | --- | --- | --- |
| Conta | `USER#email` | `PROFILE` | sal, hash scrypt, plano, franquia, usadas, `periodoFim`, os ids do Stripe, `termosVersao`, `termosAceitosEm` e `emailVerificado`. Conta nova fica com `emailVerificado` falso até o link. Conta antiga, sem o campo, continua entrando. O plano `bypass` só entra por este item: `franquia` `ilimitado` e `periodoFim` no futuro. Não há checkout. No Escritório, `usuarios` e a franquia somada ficam no perfil do titular, e o membro guarda `escritorio` com o e-mail do titular |
| Link de e-mail | `LINK#sha256` | `confirmacao` ou `senha` | e-mail e `ttl`. A confirmação vale 24 horas. A senha nova vale 1 hora. O uso apaga o item |
| Evento Stripe | `STRIPE#id` | `EVENT` | marca do webhook já aplicado, com `ttl` |
| Sessão | `SESSION#sha256` | `SESSION` | e-mail e `ttl` de 14 dias |
| Ponteiro da sessão | `USER#email` | `SESSION#sha256` | permite apagar as sessões junto com a conta |
| Conversa | `USER#email` | `CONV#uuid` | título, prévia, `harnessSessionId`, `archivedAt` e `shareToken` |
| Mensagem | `CONV#uuid` | `MSG#` + nanossegundos | papel, texto e a marca de anexo |
| Membro do escritório | `USER#titular` | `MEMBRO#email` | e-mail e a data de entrada. A mensagem do membro conta na franquia do titular |
| Convite do escritório | `CONVITE#sha256` e `USER#titular` | `CONVITE` e `CONVITE#email` | titular, e-mail convidado e `ttl` de 7 dias. O aceite apaga os dois |
| Compartilhamento | `SHARE#token` | `SHARE` | e-mail e id da conversa. Some quando a conversa é apagada |
| Andamento | `CONV#uuid` | `ANDAMENTO` | o id do envio, até doze etapas com texto e hora, e `ttl` de 10 minutos. A página lê enquanto espera a resposta |
| Pausa do tribunal | `PAUSA#sigla`, ou `PAUSA#TRT` para todos os TRTs | `PAUSA` | a corte que falhou, o tipo de falha e `ttl` de 10 minutos. A função de busca só lê e grava este item |

O hash da senha usa scrypt com `n=2**14`, `r=8`, `p=1`. O cookie guarda o token cru. A tabela guarda o SHA-256. A tabela tem recuperação pontual. Em produção, a remoção da stack não apaga a tabela.

Apagar a conta pede a senha, encerra o cliente no Stripe e apaga o perfil, as conversas, os links e as sessões. Sem o perfil, uma sessão que tenha ficado para trás deixa de abrir.

Há duas memórias. O DynamoDB é o histórico que a pessoa relê. O `harnessSessionId` é a memória do agente. A mensagem seguinte leva também o fio inteiro que está na tabela: o que a pessoa escreveu e a linha da consulta, sem a ementa do julgado. O navegador não reenvia o fio.

## A busca

Cada site com leitura automática é uma ferramenta do gateway: `buscar_tjsp`, `buscar_tjac`, `buscar_tjal`, `buscar_tjam`, `buscar_tjms`, `buscar_tjba`, `buscar_tjdft`, `buscar_tjes`, `buscar_tjpa`, `buscar_tjsc` e `buscar_trt1` a `buscar_trt24`. O nome visível ao agente leva o prefixo do alvo, `tjsp-cjsg___`. A função lê `bedrockAgentCoreToolName` no contexto e fixa a corte. Uma chamada direta, sem esse nome, continua aceitando `tribunal` no corpo; vazio é o TJSP. Corte sem leitura não vira ferramenta. O chat, quando a pessoa escolhe uma delas, manda o agente explicar o limite da página.

`SearchParams` aceita `livre`, `ementa`, `processo`, `aspas`, `classe`, `assunto`, `orgao_julgador`, `comarca`, `inicio`, `fim`, `tipo`, `pagina` e `tribunal`. `TJAC`, `TJAL`, `TJAM` e `TJMS` usam o mesmo formulário do e-SAJ, cada um no próprio host. `TJBA`, `TJDFT`, `TJES`, `TJPA` e `TJSC` leem a consulta pública da própria corte. Cada `TRT`, da 1ª à 24ª Região, usa a consulta pública em `jurisprudencia.jt.jus.br`, filtrada para essa região. Datas são `DD/MM/AAAA`, as duas juntas. No TRT e no TJES elas filtram a data de juntada. No TJES a data exibida é a de juntada. No TJPA o período filtra a data do julgamento. No TJDFT só entra um dia, com inicio e fim iguais; um intervalo não entra. `tipo` é `A` para acórdão ou `D` para decisão monocrática. `comarca`, `orgao_julgador`, `assunto` e `classe` por código valem no TJSP e só existem na ferramenta `buscar_tjsp`. A resposta traz `filtros` com o que foi consultado, para o recorte seguinte repetir a ementa na mesma ferramenta.

A resposta da ferramenta traz `total`, `busca_ampla`, `pagina` e `decisoes`. Cada decisão tem processo, classe, assunto, relator, comarca, órgão, datas, a ementa inteira e o link. Se a ementa não repete os termos, ela sai da lista e o campo `aviso` diz para não citá-la. No TRT, a ementa oficial permanece junto de um trecho do acórdão quando só o acórdão repete o termo.

O link de uma decisão do e-SAJ fica no host daquele tribunal:

```text
https://esaj.tjsp.jus.br/cjsg/getArquivo.do?cdAcordao=ID&cdForo=FORO&casChecked=true
```

`casChecked=true` abre o PDF sem a página intermediária de login no TJSP. O foro vem do HTML. Quando o tribunal não informa, fica `0`. Alguns e-SAJ pedem um código na página do arquivo; a ementa já veio na busca. No TRT o link é `https://pje.trtN.jus.br/consultaprocessual/detalhe-processo/` seguido do número do processo, com N da região.

## A página

`/` é a apresentação do JurisBusca. `/entrar` cria a conta ou entra. `/app` é o chat. `/mcp` explica a conexão de uma IA. `/termos` e `/privacidade` são públicos. O compositor tem a lista de tribunais, com uma pílula entre tribunais de justiça e regionais do trabalho. A escolha fica no `localStorage`, na chave `jurisbusca-tribunal`, e segue no campo `tribunal` da mensagem. O Vite, em desenvolvimento, e o Amplify, em produção, encaminham `/api` para a função de chat. O cookie nasce nesse domínio.

A bolha da pessoa aparece no envio. Enquanto a função trabalha, a página lê `/conversations/{id}/andamento` e mostra as etapas. A resposta substitui a espera quando a função devolve a conversa inteira.

No MCP, a ferramenta declara a interface `ui://jurisbusca/decisoes.html`. O host com MCP Apps lê o recurso, abre o HTML num iframe isolado e entrega o resultado por `postMessage`. A interface lê `structuredContent`, desenha os cartões, abre o acórdão por `ui/open-link` e informa a altura por `ui/notifications/size-changed`. O host sem MCP Apps mostra o texto da ferramenta. O som sai do navegador e pode ser desligado. A preferência fica em `localStorage`, na chave `jurisbusca-som`.

## Limites

Uma página, no máximo três. Até vinte decisões lidas no e-SAJ e dez no TRT. Pergunta até 2000 caracteres. Texto de arquivo até 12000 caracteres e doze páginas de PDF. A função de busca reserva duas execuções ao mesmo tempo, para não disparar várias consultas juntas contra o tribunal. A função de chat espera até 150 segundos. A página espera cerca de 30 segundos: a primeira página não pausa, e uma demora do e-SAJ não dispara a segunda tentativa. Cada consulta grava uma métrica com a corte e o tipo de falha. O texto buscado não entra.

## Avaliação e otimização

O harness grava os traços no grupo de log do runtime. A configuração `TjspQualidade` lê uma amostra de 10% e pontua fidelidade, correção, cumprimento da instrução, escolha da ferramenta, sucesso do pedido e o avaliador `CitacaoFiel`. Esse avaliador dá nota 1, 3 ou 5 conforme a citação repete o que a ferramenta devolveu.

`scripts/recommend.py` pede uma sugestão de instrução ou de descrição da ferramenta a partir dessas sessões pontuadas. A sugestão é impressa. Ela não substitui `agent/system_prompt.txt` nem `schema.py`.

A avaliação só vê traço se o CloudWatch Transaction Search estiver ligado na conta. Sem isso o runtime não entrega os spans.
