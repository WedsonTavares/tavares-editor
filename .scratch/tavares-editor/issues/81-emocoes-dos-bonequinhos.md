# 81: as emoções dos bonequinhos

**O que construir:** pedido do Wedson em 13/11: "podemos lançar animações nos bonequinhos quando for usar, por exemplo raiva, choro, joinha, alegria; enfim, é possível fazer eles ficarem assim?". Ao aprovar: "sim, mas sem exagero, o suficiente para dar emoção, mas sem exagero".

**Status:** done (13/11)

- [x] **No motor.** A figurinha aceita `emocao` e `emocao_em` (a palavra). Na palavra, o bonequinho mexe de leve e ganha um efeito pequeno em volta, que dura 1,8 s e some sozinho, sem sair do lugar:
  - raiva: treme e fica um pouco vermelho, com o 💢 ao lado da cabeça;
  - choro: abaixa a cabeça e solta lágrimas;
  - alegria: dois pulinhos com brilhos;
  - joinha: um pulinho e a mãozinha ao lado, com um clique;
  - susto: um salto curto com o "!";
  - dúvida: inclina a cabeça, com o "?".
- [x] **A cara vem do desenho.** O pedido do Atlas manda repetir o `gerar` do bonequinho mudando só a expressão ("angry", "crying", "happy", "giving a thumbs up", "surprised", "confused"). No máximo uma emoção por cena, só onde a fala pede.
- [x] **No painel.** A validação recusa a emoção que não existe ou fora da figurinha, e confere a cena de `emocao_em`. Trocar a fala avisa a emoção que ficou sem a palavra.
- [x] **Conferido no vídeo 04 do Lupa** (uma cópia): a França da S14 com cada emoção na palavra "reclamam". Na primeira versão, o vermelho pintava também o contorno branco e a fumacinha parecia poeira. Agora o vermelho ficou mais leve e o 💢 entrou no lugar da fumacinha, e as lágrimas ganharam um azul mais forte para aparecer sobre o corpo branco.
- [x] **O que não muda:** os vídeos já feitos (sem `emocao`, nada muda), as outras figurinhas, o Roma em Mapas (que não usa figurinha).

Testes: `tests/motores/test_motor_emocoes.py` (a emoção aparece na palavra, some sozinha e não tira o bonequinho do lugar) e `tests/servidor/test_emocoes_no_projeto.py`.
