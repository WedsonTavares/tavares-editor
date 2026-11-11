# 58: A duração do Short por canal (1 minuto ou 1 minuto e meio)

**O que construir:** o canal novo Lupa no Mapa modela o GeoGlobeTales, cujos Shorts vão de 63 a 127 segundos. O Wedson aprovou em 11/11 uma duração maior (uns 90 segundos) para esse canal. A regra da tarefa 46 (o Short tem no máximo 1 minuto, 150 palavras de fala) continua sendo o padrão de todos os canais.

**Bloqueado por:** nada.

**Status:** done (11/11)

- [x] O canal vertical ganha a duração do Short: 1 minuto (o padrão, 150 palavras de fala) ou 1 minuto e meio (225 palavras, a mesma conta de 2,5 palavras por segundo). Fica no banco (`canal.duracao_short`, vazio é 1 minuto).
- [x] A rota `PUT /api/canais/{id}/duracao-do-short` muda a duração. Só aceita 60 ou 90 e só vale para o canal vertical. Vale do próximo roteiro em diante.
- [x] O pedido do roteiro e a rodada de corte (`roteiro-de-um-minuto.md`) dizem o limite do canal ("no máximo 1 minuto e meio, ou seja, até 225 palavras"). O aviso de roteiro longo também.
- [x] A tela mostra a escolha nos detalhes do canal vertical, junto do visual do mapa.
- [x] A skill da Fábrica diz que o limite é do canal.
- [x] Testes em `tests/servidor/test_duracao_do_short.py`.
