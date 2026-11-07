# 04: Fila e etapa de roteiro

**O que construir:** criar um vídeo no canal e rodar a primeira etapa de verdade, o roteiro, pelo Claude Code e pela fila única. O andamento aparece ao vivo, o roteiro aparece no Monitor, e você aprova ou reprova com comentário. É aqui que nascem a máquina de etapas, a fila e o executor do Claude, que todas as etapas seguintes usam.

**Bloqueado por:** 03.

**Status:** done

- [x] Criar vídeo cria `01 - <título>` com manifesto e as etapas 6 a 12 (a 6 pronta, as outras bloqueadas).
- [x] Rodar o roteiro põe um item na fila. A fila roda um item por vez, para todos os perfis, em ordem de chegada.
- [x] O executor do Claude (falso nos testes) roda `claude -p` na pasta do vídeo, com as ferramentas liberadas da etapa e sem o modo que pula permissões. O progresso chega pelo canal de eventos.
- [x] A etapa só conclui se o roteiro esperado existir. Senão, falha com mensagem em português, e a fila segue.
- [x] Roteiro concluído fica "esperando aprovação". Aprovar libera a etapa 7. Reprovar exige comentário e devolve a etapa para "pronta", com o comentário como entrada.
- [x] Refazer guarda a versão anterior numa subpasta de versões e marca as etapas seguintes como desatualizadas.
- [x] Pausar segura o próximo item; retomar continua; só dá para tirar da fila um item que não começou.
- [x] Reiniciar o servidor com o mesmo banco deixa a fila pausada, e o item que rodava volta para "na fila".
- [x] "Fechar painel" com item na fila pede confirmação ("Tem N vídeos na fila. Pausar e fechar?") e, confirmado, pausa e desliga.
- [x] Cada item tem um log próprio na pasta da etapa, que dá para ler pela API.
- [x] A barra superior mostra o resumo da fila (rodando, na fila, pausada).
- [x] O pedido do roteiro é um modelo versionado no repositório, citando as skills fabrica-videos-dark e humanizer.
- [x] Cada nicho, canal e vídeo tem um `CONTEXTO.md` (formato do `handoff`). O pedido manda ler o do canal e o do vídeo e atualizar o do vídeo. A etapa só conclui com o contexto atualizado, e aprovações e reprovações também entram nele.
- [x] Tela: etapas do vídeo no Inspetor, roteiro no Monitor e Fila na faixa inferior, com blocos coloridos pelo tipo e barra de progresso.

## Comments

- 07/11/2026: conferida pela tela no Linux, com um `claude` de mentira no PATH (o de verdade usaria a assinatura): vídeo, Rodar, fila pausada, Retomar, roteiro no Monitor, Aprovar e Fechar com o número de itens.
- Eventos ao vivo por espera longa (`GET /api/eventos?depois=N`), em vez de Server-Sent Events. É mais simples de testar e continua funcionando com a janela minimizada. O resultado para a tela é o mesmo.
- Ao fechar o painel, a fila interrompe o Claude que estiver rodando e descarta o resultado. A etapa volta para a fila na próxima abertura, e nada fica rodando escondido.
- O executor de verdade do Claude tem testes com um `claude` de mentira: pasta, ferramentas, `--resume`, conta e erro. Nunca usa o modo que pula permissões.
