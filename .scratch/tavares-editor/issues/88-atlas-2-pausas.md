# 88: o Atlas 2.0, passo 2: as pausas

**O que construir:** pedido do Wedson em 13/11, sobre os passos do Atlas 2.0:

> "As pausas enquanto a informação entra, o contador e os selos, o título por palavra, a voz desde o primeiro quadro, os 60 FPS pode fazer, tá? Só no 2.0."

No Short de referência, a câmera fica parada enquanto a informação entra e anda entre uma revelação e outra. Nos vídeos do Lupa no Mapa, metade das entradas caía com a câmera andando: 37 de 73 no Karl Bushby e 46 de 82 no El Niño. Além disso, a câmera avançava devagar a cena inteira.

**Status:** done (13/11)

- [x] **Sem o avanço lento da câmera no 2.0.** A câmera chega e fica. Os outros visuais continuam com o empurrão de 3,5%.
- [x] **A viagem sai entre as revelações** (`segurar_para_revelar`). Se a viagem de uma cena, no mapa ou pelo globo, ainda estaria andando quando a primeira informação dela entra:
  - ela sai antes da cena, até 1,6 s antes, e só depois de a informação da cena anterior ficar 0,6 s na tela;
  - se ainda não couber, ela encurta até o mínimo: 0,7 s no mapa, 1,5 s no globo.

  As cenas com a linha seguida ficam como estão, porque a câmera anda com a linha.
- [x] **A viagem encurtada não vira mergulho.** Primeiro ela afasta menos no meio; só fica mais longa se, nem sem afastar, a aproximação couber abaixo do borrão. O primeiro teste no El Niño ligava o borrão numa viagem de 0,7 s.
- [x] **A câmera e os sons seguem a partida nova:** o whoosh sai na hora da viagem, e a conferência do desenho conta a viagem de onde ela sai.

Medido nas cópias dos vídeos do Lupa (entradas com a câmera andando):

| Vídeo | Atlas | Atlas 2.0 |
|---|---|---|
| El Niño | 46 | 24 |
| Darién | 27 | 14 |
| França | 46 | 24 |
| Karl Bushby (quase tudo é linha seguida) | 37 | 31 |

Testes: `tests/motores/test_motor_atlas2_pausas.py`.
