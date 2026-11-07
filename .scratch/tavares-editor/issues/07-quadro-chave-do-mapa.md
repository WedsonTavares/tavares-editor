# 07: Quadro-chave do mapa ilustrado

**O que construir:** com o roteiro aprovado num canal de estilo 1, o Claude transforma o roteiro no projeto de cenas do motor do mapa, o motor desenha três quadros, e você aprova o visual antes de gastar narração e render.

**Bloqueado por:** 01, 05.

**Status:** ready-for-agent

- [ ] A etapa 7 entra na fila depois da aprovação do roteiro, e o Claude gera o projeto de cenas por um pedido versionado.
- [ ] O projeto é validado contra um esquema do motor do mapa. Projeto inválido falha a etapa com o erro em português.
- [ ] O motor desenha três quadros (início, meio e fim), que aparecem no Monitor.
- [ ] A voz do canal é gravada no projeto.
- [ ] Aprovar libera a narração. Reprovar com comentário refaz o projeto a partir do comentário e guarda a versão anterior.
