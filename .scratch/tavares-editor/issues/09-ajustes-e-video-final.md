# 09: Ajustes e vídeo final

**O que construir:** o vídeo montado toca no Monitor. Você escreve o que quer mudar, o Claude ajusta o projeto e o vídeo é montado de novo, guardando a versão anterior. Quando estiver bom, você dá a aprovação final.

**Bloqueado por:** 08.

**Status:** ready-for-agent

- [ ] O player do Monitor toca o MP4 servido pela API, com avançar e voltar (requisições por faixa de bytes).
- [ ] A etapa 10 aceita um pedido de ajuste em texto, que põe na fila o Claude editando o projeto e, em seguida, a remontagem.
- [ ] A versão anterior do vídeo fica guardada na subpasta de versões.
- [ ] Aprovar o vídeo final (aprovação 5) conclui a etapa 10 e libera a 11. Reprovar exige comentário e volta para os ajustes.
