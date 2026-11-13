# 77: quedas de internet e do painel no meio de uma etapa

**O que construir:** em 12/11, o quadro-chave do vídeo 04 do Lupa no Mapa ("A maior fronteira da França é com o Brasil") caiu duas vezes por falta de internet. Cada queda veio depois de uns 7 minutos de trabalho:

| Tentativa | Erro | Uso perdido |
|---|---|---|
| 22:54 → 23:01 | "Can't reach the API server (ENOTFOUND)" | 1,67 mi de tokens, ~US$ 1,52 equivalente |
| 23:05 → 23:13 | "Connection dropped (ECONNRESET)" | 1 mi de tokens, ~US$ 0,52 equivalente |

O Wedson tinha achado que era a troca de conta. A troca existiu (às 19:26 a conta dinyfestas bateu no limite e o rodízio seguiu na diny.vlogs01), mas não causou as quedas. Pedido: "pode dar melhoria, inclusive fechar sem querer ou queda de energia"; "tá caindo tudo".

**Status:** done (12/11)

- [x] **A internet cai no meio.** Quando a falha é de rede ou do servidor do Claude (`erro_de_rede`: ECONNRESET, ENOTFOUND, ETIMEDOUT, "Connection dropped", "Can't reach the API", "overloaded", 500/502/503/504 e afins), o `rodar_no_rodizio` não dá a etapa por falha.
  - Ele espera 30, 60, 120 e 240 s (`ESPERAS_DA_REDE`, uns 7,5 minutos ao todo) e continua a mesma conversa do Claude, de onde parou (`CONTINUAR_DEPOIS_DA_QUEDA`).
  - O log diz "A conexão com o Claude caiu (...). Esperando 30 s e continuando de onde parou (tentativa 1 de 4)".
  - Se o painel começa a fechar durante a espera, ele para na hora.
  - Se a internet não volta, a etapa falha como antes, com o erro.
  - Erro que não é de rede falha na hora, como sempre.
  - Na Conversa, que só lê, a pergunta é refeita do zero.
- [x] **O painel fecha sem querer, ou a luz cai.** O executor avisa o número da conversa assim que o Claude Code o informa (`PedidoClaude.ao_sessao`), e a etapa o anota no banco com `retomar = 3` (`_anotar_sessao_em_andamento`).
  - A etapa interrompida continua "rodando" no banco, e na próxima abertura volta para a fila (a fila abre pausada).
  - Com o Retomar, ela continua a mesma conversa ("Esta etapa parou no meio: continuando a mesma conversa do Claude, de onde parou"), sem mandar a saída anterior para `versoes/`.
  - As contas compartilham a pasta das conversas, então qualquer conta continua a conversa.
- [x] **O que não muda:** a etapa que termina, falha por outro motivo ou é reprovada zera a retomada. "Tentar de novo" depois de uma falha de verdade recomeça do zero, como antes.

Testes: `tests/servidor/test_quedas.py`. O Claude de mentira (`apoio.ClaudeFalso`) ganhou o cenário "rede" e, como o executor de verdade, para quando o painel fecha.

**Fora do código (hipóteses, sem confirmação):** a placa de rede do pcprincipal está ligada a 100 Mbps, o que sugere cabo ou porta do roteador. Há também o adaptador "Topaz Loopback" (módulo de segurança de banco) e o Trend Micro, e o próprio erro cita "VPN, firewall ou software de segurança".
