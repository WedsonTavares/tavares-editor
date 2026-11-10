# 41: A marca d'água do canal nos vídeos

**O que construir:** pedido do Wedson em 09/11: "uma pequena marca d'água minha, para ninguém ficar copiando", em todo lugar. Escolhas dele: o @ de cada canal (não um logo nem um texto fixo), fixa e discreta no alto à esquerda; "bem discreto, para não atrapalhar os Shorts; não pode atrapalhar a visão".

**Bloqueado por:** nada.

**Status:** done (09/11)

- [x] Gravada na imagem pelos três motores (mapa, documentário e meu material), igual em todos: `motores/marca_dagua.py`. A marca d'água do YouTube Studio não serve: some quando alguém baixa o vídeo.
- [x] Discreta: Montserrat SemiBold de 28 px numa tela de 1080, branco a 42% com uma sombra leve, no alto à esquerda (no Short, abaixo da barra de cima do YouTube e longe dos botões da direita, do título e da legenda; no deitado, no canto de cima). Conferida num quadro real do Short 07.
- [x] O painel deixa `marca-dagua.json` na pasta do vídeo antes de cada quadro-chave e montagem (inclusive nos ajustes): o @ do link guardado no Placar; sem o link, o nome do canal. O Placar mostra qual marca vai sair.
- [x] Sem o arquivo, o vídeo sai como antes; os trechos e cenas já renderizados sem marca continuam valendo (a marca só entra na assinatura quando existe).
- [x] Vídeos já publicados não mudam; vale a partir do próximo quadro-chave ou montagem.
