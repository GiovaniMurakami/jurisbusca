# Administração e estratégia do JurisBusca

Regras de negócio da empresa. Não descreve arquitetura nem código.

## 1. Identidade e promessa

**O que vendemos:** pesquisa de jurisprudência publicada de segundo grau. A resposta traz a ementa oficial, os dados do julgado e o link do acórdão.

**Promessa de aquisição:** a caçada que leva várias horas no tribunal vira segundos até a citação pronta.

**O que não vendemos:** parecer jurídico, estimativa de chance de êxito, nem “IA que julga o caso”.

**Diferencial que sustenta a promessa:** a decisão como o tribunal publicou — sem resumir no lugar da ementa.

## 2. Papéis

| Papel | Faz | Não faz |
|---|---|---|
| Admin (painel) | Lê funil, canais, planos, MRR; decide cortesia/bypass; prioriza crescimento | Inventar prova comercial; ler conversas sem motivo |
| Contato / LGPD / suporte | Responde por `giovani.murakami@outlook.com` | Tratar pedido de suporte como marketing |
| Quem não é admin | Usa o produto como cliente | Acessar o painel ou criar bypass |

Painel: `https://dashboard.jurisbusca.com.br`. Só administradores.

## 3. Regras comerciais

### Planos à venda

| Plano | Preço | Franquia | Notas |
|---|---|---|---|
| Grátis | R$ 0 | 10 mensagens/mês | Porta de entrada; sem cartão; sem IA conectada; sem petição |
| Entrada | R$ 39/mês | 100 mensagens | IA conectada; sem petição |
| Profissional | R$ 99/mês | 400 mensagens | IA conectada + petição |
| Escritório | R$ 89/usuário/mês | 350 msgs/usuário (franquia somada) | Mín. 3 usuários; titular convida a equipe |

Preços oficiais são os do site e dos termos. Mudança de preço é decisão de admin e atualiza site + termos na mesma versão.

### Cortesia (plano Bypass)

- Só a equipe cria.
- Mensagens ilimitadas; o Stripe não substitui esse plano.
- Conta com senha provisória; a pessoa troca no primeiro acesso.
- Registrar fora do repositório: e-mail, quem pediu, motivo e data. Senha não entra no git.
- Contas bypass sem dono conhecido devem ser revogadas ou ter senha trocada.

### Cancelamento e reembolso

- Cancelar a renovação mantém o plano até o fim do período já pago (Stripe).
- Nos sete dias seguintes à primeira cobrança, a pessoa pode pedir cancelamento e devolução pelo e-mail de contato (como nos termos).
- Fora dessa janela: sem reembolso proporcional, salvo falha grave do serviço reconhecida pelo admin.

## 4. Dados e confiança

- Não ler conversas de clientes no dia a dia.
- Suporte: só com pedido da pessoa e o mínimo necessário para resolver.
- Não usar nome, e-mail, petição ou trecho de conversa em criativo, case ou post sem autorização escrita.
- O funil conta visitas e cliques de forma agregada: sem IP, sem e-mail de quem visitou a página pública.
- Apagar a conta é direito da pessoa; não condicionar a “falar com vendas”.

## 5. Marketing e comunicação

**Eixo:** tempo (horas → segundos) + decisão como o tribunal publicou.

**Pode:** mostrar busca real na tela; falar em ementa oficial, link do acórdão, citação conferida na forma; oferecer Grátis sem cartão.

**Não pode:**
- Inventar depoimentos, clientes nomeados ou “usado por X escritórios”.
- Tratar “economize N horas” como estatística medida — o contraste é vivido na demo.
- Prometer vitória ou parecer.
- Publicar dado de cliente ou conversa alheia.

**Campanhas:** todo link com `utm_source` (ex.: `?utm_source=instagram`). Depois da publicação, ler o canal no painel.

**Canais prioritários (agora):**
1. Instagram Reels — volume e gancho de tempo  
2. Google (SEO) — quem já busca jurisprudência no expediente  
3. LinkedIn — Escritório e sócios  
4. Depois: WhatsApp (compartilhar conversa)

Playbook de peças: skill `jurisbusca-admin` → `criativos.md`.

## 6. SEO — aparecer no Google

Objetivo: quando alguém busca coisas ligadas ao JurisBusca (jurisprudência de 2º grau, TJSP, TRT, “pesquisar acórdão”, “ementa com link”), o Google deve mostrar o site — canal `google` no painel.

### Consultas que queremos ganhar (nesta ordem)

1. Marca: `jurisbusca`, `juris busca`  
2. Intenção de ferramenta: `pesquisar jurisprudência TJSP`, `jurisprudência segundo grau`, `buscar acórdão online`  
3. Corte + tarefa: `jurisprudência TJSP`, `jurisprudência TRT`, `ementa acórdão link`  
4. Tema + corte (depois de haver página indexável): ex. `jurisprudência negativação indevida TJSP`

Promessa nas páginas: horas → segundos + ementa oficial e link. Sem parecer e sem prova inventada.

### O que já existe

- `/`, `/termos`, `/privacidade` e `/mcp` indexáveis; `/entrar`, `/app` e compartilhadas com `noindex`
- `robots.txt` e `sitemap.xml` na raiz
- Título, descrição, canonical e dado estruturado no HTML da home

### Lacuna de negócio (prioridade de produto)

Uma landing só, montada no cliente, **não ranqueia** por tribunal nem por tema. Para o Google devolver o JurisBusca nessas buscas, a empresa prioriza **páginas públicas por tribunal** (e, depois, por tema), com texto útil e HTML no primeiro byte — ver `docs/pendencias.md` (SEO).

Até isso existir: reforçar a home (título/descrição com as consultas acima), Search Console, e links a partir de Reels/LinkedIn com âncora natural (“pesquisar jurisprudência TJSP”).

### Ritual SEO (junto do funil)

1. Search Console: impressões, cliques e consultas que já trazem o site.  
2. Painel: canal `google` em 7 e 30 dias (visita → Começar).  
3. Uma ação por vez: melhorar snippet da home, pedir indexação de URL nova, ou priorizar a próxima página de tribunal.

## 7. Estratégia de crescimento (90 dias)

**Norte:** melhorar o funil nesta ordem — visita → Começar → cadastro → 1ª mensagem → checkout → pago. Consertar o maior vazamento primeiro; uma frente por semana.

**Ritmo:**
- 2–3 Reels/semana no eixo horas → segundos  
- 1 carrossel LinkedIn/semana (tempo da equipe / Escritório)  
- Toda segunda: painel em 7 e 30 dias + Search Console (canal Google)  
- Produto: destravar páginas públicas por tribunal quando for a maior trava de visita orgânica  

**Oferta:** Grátis é a porta. Upsell para Profissional ou Escritório só depois de uma 1ª mensagem útil (a pessoa já viu ementa + link).

**Hipóteses a testar:**
1. O gancho de tempo move visita→Começar mais do que o gancho só de “ementa oficial” (Instagram / LinkedIn).  
2. Consultas de ferramenta no Google (`pesquisar jurisprudência TJSP`) convertem melhor que consultas só de marca, quando houver impressão — medir canal `google`.

**O que ainda não medir no painel:** qualidade da busca, tribunal escolhido, erros de página. Não inventar esses números; decidir com o que o painel já mostra.

## 8. Ritual semanal

1. Abrir o painel (7 e 30 dias) e o Search Console.  
2. Anotar taxas etapa a etapa, top 3 canais e top consultas do Google.  
3. Escolher **uma** ação: criativo, CTA da landing, onboarding da 1ª mensagem, ou SEO (snippet / página de tribunal).  
4. Publicar com UTM (campanhas) e guardar o que saiu.  
5. Na semana seguinte, ver se a etapa ou o canal escolhido mexeu.

## Contato

Suporte, LGPD e pedidos de reembolso na janela de sete dias: `giovani.murakami@outlook.com`.
