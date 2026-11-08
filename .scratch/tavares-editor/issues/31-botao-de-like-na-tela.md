# 31: Botão de like na tela

**O que construir:** pedido do Wedson em 08/11: "encaixar o pedido de like via transição ou botão no vídeo". A transição falada já está na skill `fabrica-videos-dark` (seção "Pedido de like") e no pedido do roteiro. Falta o botão de like animado na tela.

**Bloqueado por:** —

**Status:** ready-for-agent

- [ ] Mapa: um ícone de polegar em `motores/mapa/assets/icones/`, no mesmo formato dos outros (game-icons.net, CC BY 3.0, como diz `LICENCA_game-icons.txt`, por exemplo o `thumb-up` do Delapouite). Assim o projeto pode usar `{"tipo": "icone", "icone": "thumb-up", ...}` com uma animação curta de entrada. Documentar em `motores/mapa/PROJETO.md`.
- [ ] Documentário: um elemento de botão de like por cima da imagem, sincronizado com a frase do like.
- [ ] Pedidos do quadro-chave (`quadro-chave-mapa.md`, `quadro-chave-documentario.md`): pôr o botão no instante da frase do like.
- [ ] Teste de fumaça do motor com o botão (`tests/motores`, modo `--teste`).
