# 125: remover uma conta do Claude

**O que construir:** em Contas do Claude, o botão de remover a conta (com confirmação). Ela sai do rodízio e da ordem de todos os perfis.

Pedido do Wedson (27/11): "aproveite, já tire também daqui, de contas Claude, a opção de remover. Não sei como é que faz para remover, mas as que tiver inativa aqui eu quero estar removendo". Já estava na lista de 17/11 ("removing Claude accounts with a trash icon"), deixado para depois.

**Status:** feito

## Como funciona

- `DELETE /api/contas/{id}`: apaga a linha de `conta_claude` e as de `ordem_conta`. Conta que não existe: 404.
- A pasta do login fica no PC. Ela tem `projects/` e `skills/` ligados às conversas e às skills de todas as contas: apagar a pasta poderia levar junto o que é das outras. Cadastrar de novo com o mesmo nome reaproveita a pasta e volta com o login.
- A etapa que estiver rodando na conta removida termina normalmente (a pasta continua lá); depois, o rodízio não usa mais a conta.
- Na tela, a lixeirinha em cada conta pede a confirmação na própria linha.

## Tarefas

- [x] **125a.** `Contas.remover` e a rota (`tests/servidor/test_contas.py`).
- [x] **125b.** O botão na tela, o contrato, a suíte, o commit e o push.
