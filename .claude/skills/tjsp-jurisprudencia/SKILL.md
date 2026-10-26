---
name: tjsp-jurisprudencia
description: >-
  Consulta jurisprudência publicada de segundo grau no e-SAJ, no TJBA, no
  TJDFT, no TJES, no TJPA, no TJSC e nos TRTs, da 1ª à 24ª Região. O agente tem uma ferramenta
  por site. As outras siglas estaduais não têm ferramenta e a resposta
  explica o limite da página pública. Use quando a pessoa pedir acórdão,
  ementa, jurisprudência, julgado, número de processo, ou quiser cruzar uma
  petição com decisões de segundo grau.
---

# Jurisprudência do TJSP

A consulta é a ferramenta MCP `consultar_jurisprudencia` do servidor `tjsp-jurisprudencia`. Ela chama a API do projeto. A API pede ao agente a ferramenta do site da corte. Sem tribunal na pergunta, a busca é o TJSP, na ferramenta `buscar_tjsp`. O campo da mensagem é a sigla, como TJSP ou TJBA. Código desconhecido devolve a lista aceita.

Não busque o julgado na web e não invente processo, relator, data, órgão ou ementa. Se a ferramenta falhar, diga a falha. Isto não é parecer jurídico.

## Como chamar

- `pergunta`: o pedido, em português. Tema curto ou número CNJ.
- `tribunal`: a sigla da corte, como TJSP, TJBA ou TRT2. Sem sigla, a busca é o TJSP. TRT1 a TRT24 são as regiões do trabalho. As outras siglas estaduais entram e a resposta explica o limite da página.
- `documento`: só quando houver petição ou PDF. Extraia o texto antes e envie até 12000 caracteres. Não envie o arquivo binário.

O tema da pergunta deve caber em poucas palavras jurídicas. "Erro médico oftalmológico" encontra ementa. Uma frase longa com várias palavras soltas puxa julgado fora do assunto.

A mesma conversa reutiliza a sessão. Se a resposta disser que a consulta ficou longa demais, chame outra vez: o servidor abre uma sessão nova.

## O que citar

Para cada decisão devolvida, traga o número do processo, a classe, o órgão julgador, a data do julgamento, a ementa e o campo `link` inteiro. No e-SAJ ele inclui `cdForo` e `casChecked` no host daquele tribunal. Sem esses parâmetros o e-SAJ diz que não conseguiu exibir a decisão. No TRT o link é a consulta do processo no PJe da região. Nas outras cortes copie o link que a ferramenta devolveu. Se a resposta disser que a busca é ampla, mostre o recorte e peça período, classe ou uma expressão menor. Se a ferramenta disser que a corte pede verificação ou que a leitura ainda não alcança a página, explique isso e não invente julgado.
