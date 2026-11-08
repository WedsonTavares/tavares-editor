# 22: Decupagem do meu material

**O que construir:** O Claude lê a transcrição e a skill do canal e propõe o roteiro de edição: o que fica, o que sai (erros, repetições, silêncios) e por quê, a ordem e as cenas de apoio. Você aprova ou reprova com comentário. Decisão Q38.

**Bloqueado por:** 20, 21 (o esquema do roteiro de edição), 05.

**Status:** ready-for-agent

- [ ] A etapa 7M entra na fila depois da 6M, com um pedido versionado que carrega o CONTEXTO.md e a skill do canal.
- [ ] O roteiro de edição é validado pelo esquema do motor de edição. Se for inválido, a etapa falha com o erro em português.
- [ ] Monitor: lista dos trechos com a transcrição, tocando cada trecho do arquivo original.
- [ ] Aprovar libera o quadro-chave. Reprovar com comentário refaz a decupagem e guarda a versão anterior.
- [ ] Opção "tirar também cortes verticais": a decupagem marca os trechos que viram vídeos verticais filhos (a montagem deles entra na tarefa 24).
