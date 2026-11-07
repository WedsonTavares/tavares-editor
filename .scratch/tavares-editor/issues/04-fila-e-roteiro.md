# 04: Fila e etapa de roteiro

**O que construir:** criar um vídeo no canal e rodar a primeira etapa de verdade, o roteiro, pelo Claude Code e pela fila única. O andamento aparece ao vivo, o roteiro aparece no Monitor, e você aprova ou reprova com comentário. É aqui que nascem a máquina de etapas, a fila e o executor do Claude, que todas as etapas seguintes usam.

**Bloqueado por:** 03.

**Status:** ready-for-agent

- [ ] Criar vídeo cria `01 - <título>` com manifesto e as etapas 6 a 12 (a 6 pronta, as outras bloqueadas).
- [ ] Rodar o roteiro põe um item na fila. A fila roda um item por vez, para todos os perfis, em ordem de chegada.
- [ ] O executor do Claude (falso nos testes) roda `claude -p` na pasta do vídeo, com as ferramentas liberadas da etapa e sem o modo que pula permissões. O progresso chega pelo canal de eventos.
- [ ] A etapa só conclui se o roteiro esperado existir. Senão, falha com mensagem em português, e a fila segue.
- [ ] Roteiro concluído fica "esperando aprovação". Aprovar libera a etapa 7. Reprovar exige comentário e devolve a etapa para "pronta", com o comentário como entrada.
- [ ] Refazer guarda a versão anterior numa subpasta de versões e marca as etapas seguintes como desatualizadas.
- [ ] Pausar segura o próximo item; retomar continua; só dá para tirar da fila um item que não começou.
- [ ] Reiniciar o servidor com o mesmo banco deixa a fila pausada, e o item que rodava volta para "na fila".
- [ ] "Fechar painel" com item na fila pede confirmação ("Tem N vídeos na fila. Pausar e fechar?") e, confirmado, pausa e desliga.
- [ ] Cada item tem um log próprio na pasta da etapa, que dá para ler pela API.
- [ ] A barra superior mostra o resumo da fila (rodando, na fila, pausada).
- [ ] O pedido do roteiro é um modelo versionado no repositório, citando as skills fabrica-videos-dark e humanizer.
- [ ] Cada nicho, canal e vídeo tem um `CONTEXTO.md` (formato do `handoff`). O pedido manda ler o do canal e o do vídeo e atualizar o do vídeo. A etapa só conclui com o contexto atualizado, e aprovações e reprovações também entram nele.
- [ ] Tela: etapas do vídeo no Inspetor, roteiro no Monitor e Fila na faixa inferior, com blocos coloridos pelo tipo e barra de progresso.
