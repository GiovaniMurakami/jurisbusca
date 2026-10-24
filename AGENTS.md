# Contexto para assistentes

O Assessor pesquisa jurisprudência publicada de segundo grau do TJSP. A pessoa descreve o caso, o agente consulta o e-SAJ e a conversa continua. Isto é pesquisa do que o tribunal publicou. Não é parecer, não estima chance de êxito e não diz como um caso deve ser julgado.

O pacote R `tjsp` não entra em execução. A busca fala direto com o e-SAJ.

## Onde está cada coisa

- `src/tjsp_cjsg/search.py` e `parse.py` leem uma página do e-SAJ.
- `src/tjsp_cjsg/handler.py` é a Lambda que o Gateway chama.
- `src/tjsp_cjsg/schema.py` é o contrato dessa ferramenta.
- `agent/system_prompt.txt` é a instrução do harness.
- A avaliação online fica na stack: avaliador `CitacaoFiel` e configuração `TjspQualidade`, amostra de 10%. `scripts/recommend.py` pede a otimização e não aplica o texto.
- `src/tjsp_cjsg/chat.py` é a API HTTP da página e do MCP.
- `src/tjsp_cjsg/accounts.py` e `store.py` guardam conta, cookie e histórico.
- `web/` é o site. A página pública fica em `/`. A aplicação fica em `/entrar` e `/app`.
- `src/tjsp_cjsg/mcp_server.py` é o servidor MCP local. A skill está em `.claude/skills/tjsp-jurisprudencia/`.
- `openapi.yaml` descreve a API HTTP. `docs/arquitetura.md` descreve o caminho de uma consulta.

## Regras que o código já cumpre

A busca pede uma página por vez, no máximo três, vinte decisões por página. Se o total passa de 40, a resposta leva no máximo cinco e pede um recorte. O tema vai no campo `ementa`, com duas a quatro palavras. O campo `livre` é para uma expressão literal. Sinônimos ficam desligados. Uma ementa só permanece se repetir os termos da busca. Um recorte na mesma conversa mantém a ementa já usada e acrescenta o filtro novo. O campo `classe` aceita o nome da classe; a busca troca pelo código do e-SAJ.

Cada decisão citada leva processo, classe, órgão, data, ementa e o campo `link` inteiro. O link é `getArquivo.do` com `cdAcordao`, `cdForo` e `casChecked=true`. Sem `cdForo`, o e-SAJ diz que não conseguiu exibir a decisão.

A sessão da pessoa é o cookie `tjsp_sessao`, HttpOnly. O token não vai no JSON nem no `localStorage`. A preferência de som pode ficar no `localStorage`. O texto de uma petição segue uma vez para a consulta e não é gravado; o histórico guarda só a marca de anexo.

`POST /` exige o cookie `tjsp_sessao`, o mesmo da página. É o caminho do MCP. Sem sessão a função responde 401 e não chama o agente.

A memória do agente é o `harnessSessionId` da conversa, enviado como `runtimeSessionId`. Se a consulta ficar longa demais, esse id troca e a troca falha não entra no histórico.

Entre uma página e outra do e-SAJ há uma pausa de um segundo. O User-Agent leva `TJSP_CONTACT`.

## Modelo e deploy

A região é `us-east-1`. O modelo no ar é `us.amazon.nova-2-lite-v1:0`. O Nova Pro desta conta quebra no nome da ferramenta, que contém `___`. A conta AWS é `164704185653`. Dentro de `infra/`, com o profile `default`, `npx aws-cdk deploy TjspJurisprudencia` publica produção e `npx aws-cdk deploy TjspJurisprudenciaHomolog` publica homologação. Os nomes físicos de produção não levam sufixo. Homologação usa o sufixo `homolog` na função, na tabela, no gateway e no harness, e não cria a avaliação online.

O site de produção é `https://main.d34vbamn1fgnay.amplifyapp.com` e acompanha a branch `main`. Homologação fica em `https://homolog.d34vbamn1fgnay.amplifyapp.com`, na branch `homolog` do mesmo app. Essa branch define `VITE_API_BASE=/homolog-api`. A regra `/api/<*>` encaminha para a função de chat de produção e `/homolog-api/<*>` para a de homologação. As duas tiram o prefixo.

## Verificação

`pytest` na raiz. `npm run build` em `web/`. Mudança visível no site pede o fluxo no navegador: entrar, enviar, ver a bolha sair e a resposta chegar, e abrir um link de acórdão.