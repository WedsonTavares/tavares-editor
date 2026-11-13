# 93: o Atlas 2.0 sem o tranquinho no globo, e o som um pouco mais alto

**O que construir:** o Wedson assistiu ao El Niño no Atlas 2.0 em 13/11:

> "Ficou perfeito, perfeito. Um levezinho bem pequeno quando ele abre a imagem assim, gira o mapa, abre a imagem e tem que voltar. [...] E o som, pode aumentar um pouquinho mais, tá? Claro, quando não estiver falando, aumenta um pouco mais, mas o som tá bem baixinho, no geral, mas pode aumentar um pouquinho o som quando fala, só um pouco, e quando não fala pode aumentar um pouco mais."

**Status:** done (13/11)

- [x] **O tranquinho.** Medido quadro a quadro no vídeo e no caminho da câmera do motor.
  - No começo e no fim de cada volta pelo globo, o tamanho pulava 5% num quadro (21,8 s, 42,8 s, 44,1 s, 46,4 s e 47,7 s). O projeto pede zoom 0,95. O globo da viagem usava 0,95, e a câmera do mapa ia no mínimo até 1; no Atlas, a dissolução entre o mapa e o globo escondia o pulo. No 2.0, a câmera vai até 0,95, o mínimo que o painel aceita, e os dois concordam. Nos outros visuais, o mínimo continua 1.
  - A volta do laço saía do lugar da última cena antes de a câmera chegar lá, e o mapa pulava de lugar num quadro (73,2 s). No 2.0, quando a volta começa antes de a última cena terminar de viajar, a ponte fica onde a câmera está, e a volta sai dali.
  - Os saltos grandes (12,1 s, 45,3 s e 63,9 s) são os três `impacto` do El Niño, de propósito.
  - Depois da correção, nenhum pulo no caminho da câmera do El Niño.
- [x] **O som, só no 2.0:** a voz 1 dB acima, a música 2 dB acima da de sempre e voltando em 0,2 s quando a voz para (antes, 0,6 s). Medido no El Niño:
  - a voz +0,9 dB;
  - a música +3,3 dB enquanto a voz fala (ainda uns 21 dB abaixo dela);
  - a música +6,3 dB nas pausas;
  - o total em −13,7 LUFS, dentro da conferência (−14 ± 1,5) e com o pico em −1,8 dBTP.

Testes:
- `tests/motores/test_motor_atlas2.py` (a câmera não pula entre o globo e o mapa);
- `tests/motores/test_motor_atlas2_som.py`.
