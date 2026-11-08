# 05: Perguntas no meio da etapa

**O que construir:** quando o Claude precisa de uma decisão, a etapa para, a pergunta aparece no Inspetor como formulário (no formato das rodadas: título, texto, opções e recomendação) e, depois da resposta, a etapa continua de onde parou, na mesma sessão do Claude.

**Bloqueado por:** 04.

**Status:** done

- [x] Quando o Claude (falso) grava o arquivo de perguntas e encerra, a etapa fica "esperando resposta", e a pergunta chega pelo canal de eventos.
- [x] Arquivo de perguntas inválido faz a etapa falhar com mensagem clara, sem travar a fila.
- [x] Responder grava as respostas na pasta da etapa e põe na fila a retomada da mesma sessão (`--resume`).
- [x] "Sim" aceita todas as recomendações de uma vez; também dá para responder uma por uma.
- [x] Os modelos de pedido explicam ao Claude o protocolo de perguntas.
- [x] Tela: formulário no Inspetor com a recomendação destacada e o aviso na barra superior de que há pergunta esperando.

## Comments

- 07/11/2026: conferida pela tela no Linux, com um `claude` de mentira que pergunta na primeira vez e escreve o roteiro na retomada. Funcionaram:
  - o aviso "1 pergunta esperando" na barra;
  - o formulário com a recomendação marcada;
  - o "Sim, aceitar todas";
  - a mesma sessão continuando (`--resume`);
  - as respostas guardadas em `perguntas/rodada-NN-*.json` e no `CONTEXTO.md`.
- O protocolo vai no fim de todo pedido ao Claude (`servidor/pedidos/_perguntas.md`). Um `perguntas.json` inválido fica guardado em `perguntas/` e a etapa falha, sem travar a fila.
- O banco ganhou uma migração simples: colunas novas entram num banco que já existia, sem perder nada.
- 07/11/2026, revisão (padrões e especificação), corrigido no mesmo dia:
  - dois cliques em Responder davam 500. Agora o estado é travado antes de mexer no arquivo;
  - etapa presa em "esperando resposta" quando o arquivo sumia ou vinha inválido. Agora dá para Rodar e Refazer dali;
  - só olhar as perguntas não move mais o arquivo;
  - o arquivo tem limite de 100 KB e o erro vem numa mensagem clara;
  - o registro e a retomada usam o nome do perfil (não mais "Wedson" fixo);
  - as perguntas pendentes são filtradas pelo perfil no servidor;
  - quando a etapa falha, a sessão velha deixa de ser retomada;
  - a opção "varias" ficou funcionando (escolher mais de uma).
- Mantido de propósito: as perguntas e as respostas ficam em arquivos na pasta do vídeo (`perguntas/rodada-NN-*.json`), e não numa tabela do banco. A pasta é a fonte, e o banco guarda só o estado da etapa.
