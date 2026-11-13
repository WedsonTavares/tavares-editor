# 94: o Atlas 2.0 com as regras do Short de referência e o que faltava do modelo da Bolívia

**O que construir:** pedido do Wedson em 13/11, depois de ver o El Niño no 2.0:

> "Consegue aplicar essas regras? Complementando as antigas, sem conflitos, para ficar ainda melhor o vídeo. [...] Veja a fundo se você consegue aplicar na versão 2.0 tudo que fizemos aqui, pegando o que já funciona da outra, ou simplesmente recriando a 2.0 conforme você mostrou o vídeo."

**Status:** done (13/11)

- [x] **As regras de fala do Short de referência no roteiro do 2.0** (`ritmo_do_visual`, o `{ritmo_do_visual}` do pedido do roteiro). Elas vêm depois das regras de sempre, e o texto diz que as de sempre continuam valendo:
  - a frase-guia ("Comece pelo mapa.") vem depois da tensão, que continua sendo a segunda fala;
  - a pergunta que religa a atenção vem a cada quinze a vinte segundos, no meio, e nunca no lugar da virada nem no fim (o Short continua terminando no fecho e na ponte do laço);
  - a régua brasileira entra no número grande demais para imaginar, uma ou duas por vídeo.

  Os outros visuais e o documentário não recebem nada.
- [x] **O pedido do quadro-chave do 2.0 liga a fala ao desenho:**
  - na frase-guia, o `contorno`;
  - na pergunta que religa, a tela limpa e uma coisa só (a figurinha com `"emocao": "duvida"`);
  - na régua brasileira, o `contador` e a `miniatura` lado a lado.
- [x] **A auditoria do modelo da Bolívia contra o 2.0.** Quase tudo já estava nos passos 1 a 6 e na tarefa 93. Faltavam duas coisas:
  - **a pintura que some no mergulho:** de perto (de 3.400 a 6.200 px de raio do globo), o preenchimento do país pintado some, e o satélite aparece por dentro do contorno. O contorno e o nome ficam, e na subida a pintura volta. No Atlas, nada muda;
  - **o título do ano com o complemento:** o "1879" grande e, embaixo, o "GUERRA DO PACÍFICO" menor entre duas linhas finas (`complemento`, só no 2.0).
- [x] **O que ficou de fora do modelo, de propósito:**
  - o contorno do Litoral boliviano de 1879, que era desenhado à mão para aquele vídeo (o território de outra época vai com `area` ou `linha`);
  - o "MAR?" em degradê azul, que era feito à mão para aquele título.

Testes:
- `tests/motores/test_motor_atlas2.py`;
- `tests/motores/test_motor_atlas2_titulo.py`;
- `tests/servidor/test_atlas2_no_painel.py`.
