# 62: Atlas, o brilho, o país que muda de lugar e as transições

**O que construir:** o resto do jeito do GeoGlobeTales (pedido do Wedson em 11/11: "animações, transições, movimentações... na mesma qualidade do original"):

- O brilho neon: a região que acende em verde ou em vermelho com halo, a caveira e o X vermelhos brilhando e pulsando, o círculo que pulsa em volta de um ponto e a linha da estrada com brilho.
- O tamanho real: o país pintado se solta do lugar e vai até outro continente, girando, no tamanho verdadeiro ("o Chile iria de Londres a Bagdá"). Para o Brasil: "do tamanho de", comparado com o que o brasileiro conhece.
- As transições:
  - o mapa vira um cartão inclinado em 3D sobre um fundo azul quadriculado;
  - o mergulho fundo no satélite, com borrão de movimento;
  - a neblina ou a fumaça que escurece a cena dramática;
  - a câmera que acompanha a ponta da linha enquanto ela se desenha.

**Bloqueado por:** 59.

**Status:** done (11/11)

- [x] O ritmo (11/11): no Atlas, a conferência do desenho acusa o trecho de mais de 2,5 s sem nada entrar, sair, mudar ou se mexer (`tests/motores/test_motor_ritmo_do_atlas.py`).
- [x] Os painéis modernos no Atlas: o esquema, o cartão, o gráfico e o pergaminho ainda saem em papel e letra antiga (visto no vídeo 01 do Lupa no Mapa, no painel "A REGRA"); no Atlas, eles ganham o cartão branco e a letra moderna, num lugar só (`usar_estilo`), e o pergaminho e o medalhão viram cartão e retrato (`tests/motores/test_motor_paineis_modernos.py`).
- [x] O brilho (`brilho`, a cor do halo) no pintar, na linha e no ícone, e o pulso (`pulsar`), com `com_brilho` (`tests/motores/test_motor_brilho.py`).
- [x] O país que se solta e muda de lugar no tamanho real: o evento `mover` do pintar (`para`, `girar`), com `aneis_movidos` mantendo os km no lugar novo (`tests/motores/test_motor_pais_que_muda_de_lugar.py`).
- [x] A câmera que segue a linha (11/11, antes do resto, pedido do Wedson no vídeo 01: "o mapa muda simplesmente para outro lugar quando deveria ir seguindo a linha"): `seguir` na `linha`, a câmera anda com a ponta e fica no fim da rota até a próxima cena com câmera (`tests/motores/test_motor_camera_segue_a_linha.py`).
- [x] A viagem do Atlas pela distância (11/11, pedido do Wedson: "quando for mostrar um ponto em outro lugar do mapa, deve ser mais devagar, com o globo se distanciando e depois se aproximando"): demora conforme a distância e se afasta no meio; mais de 45 graus vai sozinha pelo globo. O pergaminho e o satélite continuam com a viagem de 0,9 s.
- [x] As transições: o cartão 3D (`cartao_3d` na cena: o mapa deitado sobre a planta azul, que se endireita), o mergulho (o borrão do zoom quando a câmera aproxima rápido, sozinho) e a neblina (já existia: luz `tempestade`, ambiente `fumaca` e `escurecer`) (`tests/motores/test_motor_transicoes_do_atlas.py`).
- [x] Validação, referência, pedido do Atlas e testes.
