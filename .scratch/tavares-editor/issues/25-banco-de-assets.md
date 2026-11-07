# 25: Banco de assets do perfil

**O que construir:** Imagens, ícones, trechos e músicas usados num vídeo vão para um banco do perfil, compartilhado entre os canais, com etiquetas, origem e licença classificadas pelo Claude. Antes de baixar ou gerar, os pedidos procuram no banco. Decisão Q42 ("com opção de reaproveitamento futuro").

**Bloqueado por:** 09.

**Status:** ready-for-agent

- [ ] Concluir a montagem registra no banco os assets usados, com tipo, etiquetas, origem e licença, e liga cada um ao vídeo.
- [ ] Buscar no banco por etiqueta ou tema pela API.
- [ ] Os pedidos das etapas recebem o índice do banco e preferem reaproveitar.
- [ ] Os créditos do pacote de publicação incluem a licença dos assets reaproveitados.
- [ ] Tela: aba "Banco" com miniaturas, filtros e etiquetas.
