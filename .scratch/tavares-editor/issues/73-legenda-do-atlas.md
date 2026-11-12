# 73: a legenda do Atlas, grossa e com a palavra em amarelo

**O que construir:** pedido do Wedson em 12/11, antes de recriar o vídeo 02 do Lupa no Mapa (El Niño): "veja a legenda do modo atlas, ela tá bem magrinha, dá pra melhorar, inclusive adicionar o efeito amarelo nas palavras enquanto passam igual na versão do mapa em Roma. Não mexa em nada que não precisa".

Até aqui, a legenda do Atlas (tarefa 60) imitava a do GeoGlobeTales: Montserrat SemiBold 46, toda branca, com contorno de 1 px. No El Niño, ela quase sumia no mar escuro ("Imagine que o", "Por séculos").

**Status:** done (12/11)

- [x] **Letra.** Montserrat ExtraBold 58, com contorno escuro de 5 px e a mesma sombra suave (`legenda_do_atlas`).
- [x] **A palavra da vez** sai em amarelo (o mesmo da legenda do Roma) e um pouco acima, como no pergaminho e no satélite.
- [x] **O que fica como era.** O jeito do Atlas não muda: sem caixa alta, sem pontuação (só ? e !), no mesmo lugar (71% da altura), com o fade curto. Larga demais, a letra encolhe para caber.
- [x] **Memória do render.** Fica guardada só a última legenda desenhada, então a memória não cresce.
- [x] **O pedido do quadro-chave do Atlas** descreve a legenda nova.
- [x] **O que não muda:** a legenda do pergaminho e a do satélite (o Roma em Mapas).

No quadro de teste, a legenda passou de 0 ponto amarelo e 2.874 brancos para 2.904 amarelos e 4.292 brancos.

Testes: `tests/motores/test_motor_atlas_textos.py`.

**Junto, para a recriação do El Niño:** o vídeo antigo foi guardado para comparação (fora do estúdio): o MP4, os textos, um quadro por segundo e as folhas de contato. A pasta `musica` do Lupa está vazia; a montagem usa as faixas que estiverem lá, uma por vídeo, com a música abaixando sob a voz (tarefa 67).
