# 13: Micropúblico, formato e pautas

**O que construir:** com o canal criado, o Claude estuda o micropúblico e disseca o formato do canal modelo (a partir das legendas dos vídeos dele) e entrega 15 pautas. O grilling conduz as decisões pelo formulário de perguntas. Você aprova as pautas, e cada pauta aprovada vira um vídeo com um clique.

**Bloqueado por:** 12.

**Status:** ready-for-agent

- [ ] Ao criar o canal, as etapas 3 e 4 entram na fila sozinhas. A 4 baixa pelo yt-dlp as legendas automáticas dos vídeos do canal modelo.
- [ ] As perguntas do grilling chegam pelo formulário da tarefa 05.
- [ ] A etapa 4 grava a skill do canal (estrutura de roteiro, ganchos, ritmo e DNA visual), com versão e data de cada regra.
- [ ] Antes de cada lote de pautas, a etapa 5 confere o canal modelo e os vídeos do nicho que mais cresceram nos últimos 7 dias.
- [ ] Opção "3 versões com ganchos diferentes" ao criar o vídeo de uma pauta.
- [ ] A etapa 5 grava 15 pautas, e a aprovação 2 escolhe quais viram vídeo.
- [ ] "Criar vídeo desta pauta" cria a pasta numerada do vídeo, com a pauta como entrada do roteiro.
- [ ] Os pedidos são versionados e citam a skill fabrica-videos-dark e o método da Fábrica de Nichos.

**Nota (tarefa 15):** o Roma em Mapas já chega com `pautas.json` na pasta do canal: lista de `{numero, titulo, original, views_do_original, tema, notas, aprovada}`. As pautas desta tarefa devem usar o mesmo arquivo.

**Nota (revisão da tarefa 11):** a regra do frescor da Q36, "regra da skill do canal com mais de 30 dias sem vídeo validado vai para revisão" (spec, módulo 20), ainda não está em nenhuma tarefa. A base já existe: `skill/historico.json` grava a data de cada versão e `publicacao.json` a data de cada decisão. Fazer junto com a etapa 4 desta tarefa, que escreve a primeira versão da skill.
