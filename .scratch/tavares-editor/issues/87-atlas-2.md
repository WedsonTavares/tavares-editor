# 87: o Atlas 2.0, o Atlas num globo só (passo 1)

**O que construir:** pedido do Wedson em 13/11, depois da vistoria do Short de referência ("Por que os Estados Unidos são tão poderosos?"):

> "O nosso, às vezes, o mapa gira, mas ele engloba uma foto [...] esse aí acontece, as animações tudo no mapa mesmo."

> "Crie um novo visual, Atlas 2.0 [...] não pode se perder nesse novo visual nada do que tem o outro, SEO, tudo que já foi feito [...] muito cuidado, não mexa em nada do que já funciona."

**Status:** done (13/11), passo 1 de 6

- [x] **Um visual novo, `atlas2`, escolhido no mesmo seletor:**
  - no canal ("Atlas 2.0 (o Atlas num globo só: gira e aproxima sem trocar de imagem)");
  - ou só num vídeo.

  O Atlas, o satélite e o pergaminho não mudam, e nenhum canal muda sozinho.
- [x] **Tudo do Atlas vale nele:**
  - os mesmos elementos (pintar, etiqueta, figurinha com emoção, retrato, alfinete com bandeira, texto na linha, seguir);
  - a mesma letra, a legenda e os sons;
  - o laço, o crédito da NASA, a ficha de SEO e o post das 18h.

  No painel, todo lugar que perguntava "é o Atlas?" passou a perguntar "é um dos Atlas?". O pedido do quadro-chave leva o texto do Atlas palavra por palavra, mais uma nota curta do globo.
- [x] **Um globo só, do espaço ao close** (`MapaGlobo` no motor):
  - o mapa da cena é o próprio globo, na projeção ortográfica;
  - o zoom do Atlas vira o raio do globo, então o enquadramento de cada cena é o mesmo do Atlas;
  - a textura de perto é a base regional de 60 px por grau, com a do mundo onde ela não chega;
  - as fronteiras são desenhadas como vetores no globo.
- [x] **O que é preso no mapa gira com o globo:**
  - na viagem, o país pintado, os nomes, as linhas e os ícones continuam na tela, girando com a Terra;
  - o que vai para o outro lado some no horizonte.

  No Atlas, isso espera o globo pousar.
- [x] **A viagem não troca de imagem:** sem a dissolução do mapa plano no globo, a chegada na cena muda menos de 2 níveis de cinza por quadro.

Custo: o quadro do 2.0 demora cerca do dobro para renderizar (a projeção do globo em cada quadro).

**Os próximos passos** do plano aprovado, cada um testado e conferido num vídeo:
1. as pausas enquanto a informação entra;
2. as animações novas (contador, selo, contorno, carimbo, régua, anel);
3. o título palavra por palavra;
4. a voz no quadro 0 e o som mais calmo;
5. 60 quadros por segundo como opção.

Testes:
- `tests/motores/test_motor_atlas2.py`;
- `tests/servidor/test_atlas2_no_painel.py`.
