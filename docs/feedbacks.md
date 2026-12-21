# Feedbacks dos usuários

Registros enviados pela caixa **Feedback** dentro do JurisBusca (`POST /feedback` → partição `FEEDBACK` na tabela de produção) e visíveis em tempo real em `https://dashboard.jurisbusca.com.br`.

Para atualizar este arquivo com os feedbacks mais recentes de produção sem duplicar linhas:

```bash
.venv/bin/python scripts/sincronizar_feedbacks.py
```

Também é possível copiar o bloco Markdown pronto direto pelo botão **Copiar para feedbacks.md** na dashboard.

## Registros

<!-- FEEDBACKS:INICIO -->
_Nenhum feedback registrado ainda._
<!-- FEEDBACKS:FIM -->

## Triagem e decisões

- **Tribunais pedidos:** priorizar conforme repetição entre contas reais (excluindo contas internas).
- **Problemas na 1ª busca:** cruzar com a coluna *1ª busca* e o cartão *Buscas por tribunal* na dashboard.
