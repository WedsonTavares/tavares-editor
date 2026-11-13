# 95: o pedido de like do Atlas 2.0, no estilo do aplicativo

**O que construir:** pedido do Wedson em 13/11:

> "O pedido de like via emoji ali tá feio, tá estranho. Tem como modernizar e trazer uns mais bonito? E mais responsivo? Mais animados?"

Fiz três modelos com os ícones 3D do Fluent Emoji (Microsoft, MIT), em "Atlas 2.0 - modelos do pedido de like" na Área de Trabalho:
1. os botões em pílula 3D com a mãozinha;
2. o polegar 3D gigante;
3. o estilo do aplicativo, na lateral.

Ele escolheu: "Eu gostei mais do estilo 3."

**Status:** done (13/11)

- [x] **O `curtir` no Atlas 2.0:** os botões redondos de curtir e de se inscrever, um embaixo do outro na lateral direita, com o polegar e o sino 3D. Eles entram e saem deslizando pela direita.
- [x] **A mãozinha 3D toca um e depois o outro:**
  - o círculo pisca, fica vermelho em degradê e solta uma onda;
  - o polegar pula com o "+1";
  - o sino balança e toca.
- [x] **Os sons:**
  - o pop na entrada e o clique do botão de curtir em cada toque;
  - o sino 0,14 s depois do segundo toque (colado ao clique, o motor ficava só com o mais forte).
- [x] **Os ícones** ficam em `motores/mapa/assets/curtir_3d`, com a licença.
- [x] **Nos outros visuais, o botão é o de sempre**, centrado acima da legenda.

Testes: `tests/motores/test_motor_atlas2_curtir.py` (e o `test_motor_curtir.py` de sempre, sem mudança).
