# 86: o tempo de criação de cada vídeo

**O que construir:** pedido do Wedson em 13/11:

> "Quando for criar um vídeo, além do custo do vídeo e dos tokens, coloque o tempo de criação dele. Por exemplo, demorou meia hora, uma hora, 30 minutos."

**Status:** done (13/11)

- [x] **O tempo sai dos logs das etapas** (`servidor/tempo_de_criacao.py`). Cada rodada grava `logs/NN-etapa-AAAAMMDD-HHMMSS.log`, com a hora em cada linha, e vai da primeira à última linha; a rodada que passa da meia-noite também conta certo. Nada muda na execução das etapas, e os vídeos já feitos também ganham o tempo.
- [x] **Duas medidas:**
  - **trabalho**: a soma das rodadas, o tempo das máquinas;
  - **do começo ao fim**: conta também as aprovações e as esperas.

  Refazer uma etapa soma no tempo, como já soma no custo.
- [x] **Na aba Métricas:** a seção "Tempo de criação", logo abaixo do custo da IA, com o tempo de cada etapa e as rodadas.
- [x] **No Placar:** a coluna "Tempo", ao lado do "Custo IA".

Conferido nos vídeos do Lupa no Mapa:
- Darién: 46 min de trabalho (51 min do começo ao fim);
- Karl Bushby: 1 h 41 min;
- França: 1 h 14 min;
- El Niño: 2 h 40 min, somando as três versões.

Testes: `tests/servidor/test_tempo_de_criacao.py`.
