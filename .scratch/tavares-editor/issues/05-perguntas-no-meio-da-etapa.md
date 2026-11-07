# 05: Perguntas no meio da etapa

**O que construir:** quando o Claude precisa de uma decisão, a etapa para, a pergunta aparece no Inspetor como formulário (no formato das rodadas: título, texto, opções e recomendação) e, depois da resposta, a etapa continua de onde parou, na mesma sessão do Claude.

**Bloqueado por:** 04.

**Status:** ready-for-agent

- [ ] Quando o Claude (falso) grava o arquivo de perguntas e encerra, a etapa fica "esperando resposta", e a pergunta chega pelo canal de eventos.
- [ ] Arquivo de perguntas inválido faz a etapa falhar com mensagem clara, sem travar a fila.
- [ ] Responder grava as respostas na pasta da etapa e põe na fila a retomada da mesma sessão (`--resume`).
- [ ] "Sim" aceita todas as recomendações de uma vez; também dá para responder uma por uma.
- [ ] Os modelos de pedido explicam ao Claude o protocolo de perguntas.
- [ ] Tela: formulário no Inspetor com a recomendação destacada e o aviso na barra superior de que há pergunta esperando.
