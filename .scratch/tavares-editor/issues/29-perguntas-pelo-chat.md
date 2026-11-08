# 29: As perguntas do Claude, tudo pela Conversa

**O que construir:** pedido do Wedson em 08/11: "seria interessante se as perguntas fossem sendo feitas pela IA durante a criação pra não ter dúvidas, tudo via chat".

**Bloqueado por:** 05 (perguntas), 26 (Conversa).

**Status:** done

- [x] O Claude pergunta antes de decidir o que é do Wedson: quando o pedido, a pauta, o original e o contexto não decidem uma escolha que muda o vídeo (gancho, fecho, fato não confirmado, duração, tom). Uma rodada só, até 4 perguntas, cada uma com contexto e recomendação. Detalhe pequeno ele decide e anota no CONTEXTO.md (`pedidos/_perguntas.md`, que vale para toda etapa do Claude). O roteiro confere isso antes de escrever.
- [x] As perguntas aparecem dentro da Conversa, no balão em que o Claude perguntou, com as opções em botões, a recomendação marcada, "Enviar respostas" e "Aceitar todas as recomendações". Sem janela por cima.
- [x] Quando o Claude pergunta no vídeo aberto, o Inspetor abre a Conversa sozinho (menos com uma janela aberta nas Etapas); a aba ganha um ponto enquanto há pergunta esperando. "Responder perguntas", nas Etapas, e o aviso "pergunta esperando" da barra de cima levam à Conversa do vídeo.

**Revisão em dois eixos, corrigida:** o balão da pergunta entra na Conversa antes de a etapa mudar de estado (o formulário não pula de lugar nem perde o que foi marcado); na retomada (com as respostas ou depois do limite de conta) o Claude não é convidado a perguntar de novo, e a pesquisa de nichos não recebe esse texto; o ponto da aba vem das etapas do próprio vídeo (sem a lista de outros perfis, sem acender no vídeo errado); a aba não troca sozinha com Reprovar ou Confirmar voz aberto; no vídeo que segue um original, o Claude não pergunta o que já vem dele. O limite de 4 perguntas fica no pedido, sem trava no validador (uma quinta pergunta não deve derrubar a etapa).
