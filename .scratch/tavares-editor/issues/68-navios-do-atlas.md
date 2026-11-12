# 68: os navios do Atlas

**O que construir:** pedido do Wedson em 11/11, no vídeo 02 do Lupa no Mapa (El Niño): "ele criou uns navios branquinhos de recorte, mas poderia colocar uns naviozinhos legais, bem feitinhos, alinhados com o design do vídeo, inclusive até as animações dos navios se movimentando quando for o caso."

O navio do vídeo era o ícone `caravel`, a silhueta branca do game-icons, parada no Pacífico.

**Status:** done (11/11)

- [x] Quatro navios gerados no ComfyUI do D: (FLUX.1 schnell, Apache-2.0) e recortados pelo BiRefNet, no estilo das figurinhas, de lado e virados para a direita: caravela, cargueiro, pesqueiro e veleiro, escolhidos entre 12 (`assets/navios_atlas`, com a `LICENCA.txt`).
- [x] No Atlas, o ícone de barco vira o navio desenhado, com o contorno branco das figurinhas (`navio_do_icone`, `imagem_do_navio`). Com `mover`, ele anda virado para o lado em que vai e deixa uma esteira em V atrás da popa, que some depois da chegada (`desenhar_espuma`); parado, joga de leve na água (o balanço que o ícone já tinha).
- [x] A validação aceita no Atlas o `cargo-ship` e o `sailboat`, que não existem como ícone mas existem como navio (só no elemento ícone). No satélite e no pergaminho, nada muda.
- [x] O pedido do Atlas e o PROJETO.md dizem para usar o `mover` quando o navio viaja.

Testes: `tests/motores/test_motor_navios_do_atlas.py` e `tests/servidor/test_atlas_no_projeto.py`.
