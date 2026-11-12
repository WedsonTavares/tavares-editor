# 75: o custo da IA de cada vídeo

**O que construir:** pedido do Wedson em 12/11: "se eu usar o Fable, o vídeo sairia mais rápido? Quanto gastaria de tokens? Tem como registrar quantos tokens ou quantos % se gastou em um vídeo? Assim consigo precificar cada vídeo x retorno". E depois: "sim, pode fazer".

**A resposta sobre o Fable.** O Fable 5.2 custa o dobro do Opus 5.5 (US$ 8 e 40 por milhão de tokens, contra 4 e 20). Ele também pensa mais em cada pedido, então não deixaria o vídeo mais rápido. No El Niño antigo (11/11), as etapas levaram:

| Etapa | Tempo |
|---|---|
| Roteiro | 13 min |
| Quadro-chave | 35 min |
| Narração | 4 min |
| Montagem | 5 min |
| Pacote | 1,5 min |

São uns 45 de 58 minutos no Claude.

**Status:** done (12/11)

- [x] **Ler o uso.** No fim de cada chamada, o Claude Code manda o evento `result` com os tokens (entrada, cache criado, cache lido e saída), `total_cost_usd`, `duration_ms` e `num_turns`. O executor lia o evento e jogava o uso fora; agora `ResultadoClaude.uso` o guarda (`uso_do_resultado`). Se a versão do Claude Code não informar, fica `None`.
- [x] **Anotar por etapa.** Toda chamada passa pelo `rodar_no_rodizio`. Ali, o uso é anotado em `uso-da-ia.json`, na pasta onde o Claude rodou (a do vídeo, nas etapas do vídeo), com a etapa, o modelo e o esforço. A etapa vem de `ETAPA_DO_USO`, marcada junto do esforço. A Conversa entra como "conversa".
  - O log da etapa ganha a linha "Uso do Claude: … de tokens (saída …), ~US$ … equivalente à API, … min".
  - Se a gravação falhar, a etapa segue normal.
- [x] **A aba Métricas** mostra "Custo da IA neste vídeo": o total (US$ equivalente, tokens e tempo de Claude) e uma tabela por etapa.
- [x] **O Placar** ganha a coluna "Custo IA", ao lado das views.
- [x] **Os limites do registro:**
  - Na assinatura não se paga por token: o valor é o que custaria pela tabela da API e serve para comparar os vídeos.
  - A porcentagem do limite da assinatura não vem nas chamadas automáticas; só o `/usage`, de forma interativa, mostra.
  - Os vídeos feitos antes de 12/11 ficam sem registro.

Testes: `tests/servidor/test_uso_da_ia.py`.

**Depois:** se o Wedson disser quanto paga por conta, dá para mostrar também a parte do plano que cada vídeo consumiu, como estimativa.
