# 38: O globo (abertura e mudanças grandes de lugar)

**O que construir:** pedido do Wedson em 09/11: "iniciar em um mapa-múndi redondo que dá um zoom lá onde é Roma ou o lugar que seja, e ficar girando no meio do vídeo pra achar o lugar, dando zoom e encolhendo", "com cuidado e sem exageros, apenas pra dar uma imersão maior".

**Bloqueado por:** nada.

**Status:** done (09/11)

- [x] A textura do mundo no estilo do mapa base (mar manchado, água rasa junto da costa, contorno marrom, pergaminho), feita do Natural Earth 1:50m (domínio público) por `scripts/gerar_mundo.py`: `motores/mapa/assets/mundo.jpg`. Só os lagos grandes.
- [x] O motor desenha a Terra em projeção ortográfica (numpy; sem numpy, a viagem fica no mapa plano), com luz suave e um halo fraco.
- [x] `"globo"` na cena: na abertura, a Terra inteira gira de `de` até a câmera da cena e aproxima; no meio do vídeo, o mapa afasta (pouco, se o lugar é perto), gira e aproxima. Nas dissoluções a Terra fica parada no ponto e na escala do mapa plano, sem costa dupla.
- [x] No globo só aparecem os painéis e a legenda; o que é preso ao mapa espera o mergulho (e a conferência do desenho também não acusa).
- [x] Sem exagero: no máximo 3 cenas com globo por vídeo, e a câmera de chegada no mapa. A validação do painel e o PROJETO.md cobrem.

**Fica para depois (tarefa 39, se o Wedson quiser):** o mapa plano do mundo inteiro, nítido em qualquer zoom e com relevo. Hoje o globo só chega a lugares que o mapa plano mostra (de -14 a 46 de longitude e de 0 a 72 de latitude).
