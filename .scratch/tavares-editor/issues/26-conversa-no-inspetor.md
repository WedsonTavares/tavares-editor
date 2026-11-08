# 26: Conversa no Inspetor

**O que construir:** pedido do Wedson em 08/11: "esse Inspetor deveria ter um chat, pra pedir correções, melhorias e ser um meio de interagir com a IA de criação, ou ela mesma fazer perguntas". Uma aba Conversa no Inspetor, ao lado de Etapas, para o vídeo e para o canal escolhidos.

**Bloqueado por:** 05 (perguntas), 09 (pedir ajuste).

**Status:** ready-for-agent

- [ ] A conversa mostra, em ordem, as perguntas que o Claude fez (com as suas respostas), os seus pedidos de correção (reprovações e ajustes) e as mensagens livres.
- [ ] Com uma etapa esperando a sua aprovação, a mensagem vira o pedido de correção dela (o mesmo caminho do Reprovar e do Pedir ajuste), e o Claude refaz.
- [ ] Sem etapa esperando, a mensagem é uma pergunta: o Claude responde lendo os arquivos do vídeo e do canal, sem mudar nada, e diz como pedir a mudança.
- [ ] As perguntas do próprio Claude (perguntas.json) aparecem na conversa com o formulário de resposta.
- [ ] Tudo fica no CONTEXTO.md da pasta, para a continuidade em outra conta ou sessão.
- [ ] A conversa usa o rodízio de contas e não roda com o painel fechado.
