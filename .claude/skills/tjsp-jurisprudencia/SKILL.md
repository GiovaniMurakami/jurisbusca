---
name: tjsp-jurisprudencia
description: >-
  Consulta jurisprudência publicada de segundo grau do TJSP no e-SAJ.
  Use quando a pessoa pedir acórdão, ementa, jurisprudência, julgado do
  Tribunal de Justiça de São Paulo, número de processo do TJSP, ou quiser
  cruzar uma petição com decisões de segundo grau.
---

# Jurisprudência do TJSP

A consulta é a ferramenta MCP `consultar_jurisprudencia` do servidor `tjsp-jurisprudencia`. Ela chama a API do projeto. A API pesquisa o e-SAJ e devolve o que encontrou.

Não busque o julgado na web e não invente processo, relator, data, órgão ou ementa. Se a ferramenta falhar, diga a falha. Isto não é parecer jurídico.

## Como chamar

- `pergunta`: o pedido, em português. Tema curto ou número CNJ.
- `documento`: só quando houver petição ou PDF. Extraia o texto antes e envie até 12000 caracteres. Não envie o arquivo binário.

O tema da pergunta deve caber em poucas palavras jurídicas. "Erro médico oftalmológico" encontra ementa. Uma frase longa com várias palavras soltas puxa julgado fora do assunto.

A mesma conversa reutiliza a sessão. Se a resposta disser que a consulta ficou longa demais, chame outra vez: o servidor abre uma sessão nova.

## O que citar

Para cada decisão devolvida, traga o número do processo, a classe, o órgão julgador, a data do julgamento, a ementa e o campo `link` inteiro. Ele inclui `cdForo` e `casChecked`. Sem esses parâmetros o e-SAJ diz que não conseguiu exibir a decisão. Se a resposta disser que a busca é ampla, mostre o recorte e peça período, classe ou uma expressão menor.
