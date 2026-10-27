# Jurisprudência do TJSP

Um agente consulta os julgados de segundo grau publicados no e-SAJ do TJSP, do TJAC, do TJAL, do TJAM e do TJMS, na consulta pública do TJBA, do TJDFT, do TJES, do TJPA e do TJSC, e nos TRTs da 1ª à 24ª Região. As outras cortes estaduais estão no seletor e a busca explica o limite da página pública. A resposta traz o que a busca devolveu: número, órgão, data e ementa. A conversa fica no AgentCore Harness. A busca fica numa função Lambda, publicada por um AgentCore Gateway.

O contrato HTTP está em `openapi.yaml`. O caminho de uma consulta está em `docs/arquitetura.md`. `AGENTS.md` é o contexto para quem altera o código com um assistente.

A consulta pede uma página por vez, no máximo três, com até vinte decisões. Ela não baixa autos nem pasta digital.

## Busca local

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
python -m tjsp_cjsg --processo "1015366-43.2020.8.26.0008"
```

`TJSP_CONTACT` entra no User-Agent enviado ao tribunal. Use um identificador seu.

```bash
pytest
```

`pytest` não chama a API. O e2e de homologação é `pytest -m e2e`. Ele lê `ASSESSOR_E2E_EMAIL` e `ASSESSOR_E2E_SENHA` do ambiente ou do `.env`. A senha fica fora do repositório. O teste entra, pede um processo e confere o fechamento da conversa.

## Página

O front em `web/` abre na página do JurisBusca. A aplicação, com cookie `HttpOnly`, histórico e conversa que continua, fica em `/entrar`. Em desenvolvimento o Vite encaminha `/api` para a função `Chat`. No Amplify, a regra `/api/*` faz o mesmo, para o cookie ficar no domínio da página.

```bash
cd web
npm ci
VITE_API_URL=https://url-da-funcao.lambda-url.us-east-1.on.aws/ npm run dev
```

O Amplify publica essa pasta. O endereço da função entra na variável `VITE_API_URL` antes do build.

## Claude Code e outras IAs

Quem está em outra rede não roda o projeto. O passo a passo público fica em `/mcp`. Produção usa `https://api.jurisbusca.com.br/mcp` e homologação usa `https://homologapi.jurisbusca.com.br/mcp`. No Claude do site, a pessoa escolhe Sign in now e entra com a conta desse ambiente. No Claude Code, o conector entra com `claude mcp add --transport http jurisbusca` e o endereço do ambiente; dentro do Claude Code, `/mcp` abre o mesmo login. No Cursor, no VS Code e no ChatGPT o caminho é o mesmo login: a página `/mcp` tem os botões de instalar e os passos. O acesso dura 8 horas, renova por até 90 dias, gasta a franquia da conta e deixa de valer quando a senha troca ou a conta é apagada. A ferramenta é `consultar_jurisprudencia`. Sem sigla em `tribunal`, a busca é o TJSP.

Nesta máquina, o mesmo servidor sobe em stdio com `sh scripts/mcp.sh`. O `.mcp.json`, o `.cursor/mcp.json` e o `.vscode/mcp.json` registram esse comando. A entrada local usa `TJSP_SESSAO`, ou `TJSP_EMAIL` e `TJSP_PASSWORD`, ou um arquivo `.env.mcp` na raiz.

## Deploy

A conta precisa de um modelo habilitado no Bedrock e de AgentCore na região. O padrão da stack é `us-east-1` e o modelo `us.amazon.nova-2-lite-v1:0`, que aceita o nome da ferramenta do gateway. O Nova Pro desta conta quebra nesse nome. A Anthropic exige um formulário de caso de uso; depois que ele for aceito, dá para trocar com `--context modelId=us.anthropic.claude-sonnet-4-6`.

```bash
cd infra
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
npx aws-cdk bootstrap aws://$CDK_DEFAULT_ACCOUNT/us-east-1
npx aws-cdk synth
npx aws-cdk diff
npx aws-cdk deploy --context contact=seu-contato
```

O GitHub Actions repete esse deploy. Um pull request para `production` ou `homolog` roda `pytest` e o TypeScript da página. O push em `homolog` publica `TjspJurisprudenciaHomolog`. O push em `production` publica `TjspJurisprudencia`. O Amplify publica o site no mesmo push. Os Environments `homolog` e `production` guardam `AWS_ROLE_TO_ASSUME`, `STRIPE_SECRET_KEY`, `STRIPE_PRICE_ENTRADA`, `STRIPE_PRICE_PROFISSIONAL` e `STRIPE_PRICE_ESCRITORIO`. O papel de cada ambiente só é assumido pelo GitHub via OIDC e, em seguida, assume os papéis do CDK já existentes na conta.

A função de busca tem concorrência reservada em 2, para não disparar várias consultas ao mesmo tempo contra o tribunal.

Depois do deploy, o output `HarnessArn` entra na pergunta:

```bash
pip install -e ".[aws]"
python scripts/invoke_harness.py --region us-east-1 --harness-arn "$HARNESS_ARN" \
  "Quais acórdãos de janeiro de 2024 tratam de erro médico no processo 1015366-43.2020.8.26.0008?"
```

Quem chama o harness precisa de `bedrock-agentcore:InvokeHarness` e `bedrock-agentcore:InvokeAgentRuntime` no ARN do harness. A entrada é SigV4. O mesmo `session-id`, com pelo menos 33 caracteres, continua a conversa.

A stack também publica a avaliação online. Os outputs `OnlineEvaluationConfigArn` e `EvaluatorArn` entram na sugestão de otimização. O comando imprime o texto sugerido e não grava o prompt.

```bash
python scripts/recommend.py --region us-east-1 --wait \
  --type prompt \
  --online-evaluation-arn "$ONLINE_EVALUATION_CONFIG_ARN" \
  --evaluator-arn "$EVALUATOR_ARN"
```

`--type ferramenta` sugere a descrição de `buscar_tjsp` e não usa o avaliador.

Isto devolve pesquisa dos julgados publicados. Não é parecer jurídico.
