---
name: tjsp-jurisprudencia
description: >-
  Consulta jurisprudência publicada de segundo grau no e-SAJ do TJSP, TJAC,
  TJAL, TJAM e TJMS, e no TRT-15. Use quando a pessoa pedir acórdão, ementa,
  jurisprudência, julgado desses tribunais, número de processo, ou quiser
  cruzar uma petição com decisões de segundo grau.
---

# Jurisprudência do TJSP

A consulta é a ferramenta MCP `consultar_jurisprudencia` do servidor `tjsp-jurisprudencia`. Ela chama a API do projeto. A API pesquisa o tribunal e devolve o que encontrou. Sem tribunal na pergunta, a busca é o TJSP. Os códigos são TJSP, TJAC, TJAL, TJAM, TJMS e TRT15.

Não busque o julgado na web e não invente processo, relator, data, órgão ou ementa. Se a ferramenta falhar, diga a falha. Isto não é parecer jurídico.

## Como chamar

- `pergunta`: o pedido, em português. Tema curto ou número CNJ.
- `documento`: só quando houver petição ou PDF. Extraia o texto antes e envie até 12000 caracteres. Não envie o arquivo binário.

O tema da pergunta deve caber em poucas palavras jurídicas. "Erro médico oftalmológico" encontra ementa. Uma frase longa com várias palavras soltas puxa julgado fora do assunto.

A mesma conversa reutiliza a sessão. Se a resposta disser que a consulta ficou longa demais, chame outra vez: o servidor abre uma sessão nova.

## O que citar

Para cada decisão devolvida, traga o número do processo, a classe, o órgão julgador, a data do julgamento, a ementa e o campo `link` inteiro. No e-SAJ ele inclui `cdForo` e `casChecked` no host daquele tribunal. Sem esses parâmetros o e-SAJ diz que não conseguiu exibir a decisão. No TRT-15 o link é a consulta do processo no PJe. Se a resposta disser que a busca é ampla, mostre o recorte e peça período, classe ou uma expressão menor.
