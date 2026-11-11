# 65: a câmera entre as cenas do Atlas e o Karl na abertura

**O que construir:** o vídeo 01 do Lupa no Mapa (Karl Bushby), refeito depois da tarefa 62. O Wedson, em 11/11: "a foto não aparece na hora que menciona o nome do cara" e "em vez de só seguir o mapa de forma fluida, ele joga para um lado, depois joga para o outro... erros de transição, de segmento da linha, de coerência".

O caminho da câmera, medido quadro a quadro pelo próprio motor e conferido nos quadros do vídeo:

- **A foto (0,4 s):** o Karl entra na palavra "Karl", mas a abertura é o globo girando, e por cima do globo só saíam os painéis. A figurinha só aparecia aos 3,6 s, em "voltar para casa".
- **S04 para S05 (15,2 s) e S07 para S08 (27,2 s):** a linha seguida acabava 0,6 s depois de a cena seguinte começar. O motor só soltava a câmera numa cena que começasse depois da linha, então o globo automático dessa cena saía de onde a câmera estava antes da linha: a Patagônia e a América Central. A câmera voltava e subia de novo. O zoom das cenas (o Darién em 3,2 e Bering em 4) nunca acontecia, e os ícones se encavalavam.
- **S10 (38 a 41,6 s):** a linha da Sibéria ao Irã começava com o globo girando e se desenhava escondida. O globo pousava na Sibéria, e o vídeo pulava para o Irã, com a linha já pronta.
- **A rota:** a linha amarela para na fronteira do Irã, e a do nado começa em Aktau, sem ligação entre as duas.

**Status:** done (11/11)

- [x] A cena que começa com a linha seguida ainda se desenhando espera: a câmera continua com a ponta, e a viagem dessa cena sai do fim da rota quando a linha acaba (`partida`). O globo dela, se houver, também.
- [x] A linha seguida que começa enquanto o globo da cena gira espera ele pousar, e o globo (e a câmera da cena) pousam no começo dela. O som da linha vai junto (`Traco.adiar`). Tudo é refeito até ficar estável (`preparar_camera`).
- [x] A viagem pela linha de data (o Bering) vai pelo globo, no tempo da distância de verdade (2,2 s), não no do mundo inteiro.
- [x] No Atlas, o que é preso na tela (a figurinha sem `pos` no mapa ou em tela cheia, e o ícone, o rótulo e a etiqueta em {"x", "y"}) aparece por cima do globo, e a revisão do desenho mede igual (`no_globo`).
- [x] A rota é uma só: no pedido do Atlas e no PROJETO.md, cada linha começa onde a anterior parou, e o trecho que a narração pula ainda vai na linha.
- [x] Testes: `tests/motores/test_motor_camera_entre_cenas_do_atlas.py`. No projeto do Karl, os globos caíram de 6 para 4, e os quadros foram conferidos numa cópia.
