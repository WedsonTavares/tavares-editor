# 59: O visual Atlas, o satélite com os países pintados

**O que construir:** o recurso principal dos Shorts do GeoGlobeTales, que o canal Lupa no Mapa modela: o país pintado de cor sólida sobre o satélite, com o nome por cima (o Brasil verde, a Espanha laranja), a cor que muda quando a história muda de dono e a tinta que se espalha de um país para o vizinho. O Wedson aprovou em 11/11 e pediu que fosse um modo novo no seletor, só para esse canal: "já temos o modo pergaminho e o modo satélite; qual o nome do estilo que vai fazer nesse novo? Vai dar uma opção para ele no seletor?". O Roma em Mapas, no satélite, não muda.

**Bloqueado por:** nada.

**Status:** done (11/11)

- [x] O seletor "Visual do mapa" do canal ganha o terceiro visual, **Atlas** (`atlas`): o mesmo satélite, o globo no espaço e o mundo inteiro, com os países pintados. O pergaminho e o satélite ficam como estavam.
- [x] O elemento `pintar` enche de cor um país (`pais`), vários (`paises`, com `escalonar` entre um e outro) ou estados (`estado`/`estados`, com o `pais` quando o nome se repete), com as fronteiras de hoje que o destaque já usa. Só vale no Atlas: no pergaminho e no satélite, a validação recusa e manda usar o destaque.
- [x] As fronteiras trazem os buracos (o Lesoto dentro da África do Sul): a pintura segue a regra par-ímpar, e o buraco fica sem tinta.
- [x] `cor` (padrão verde), `opacidade` (padrão 0,92, quase liso como no original), contorno mais escuro, `entrada` (a tinta aparece) ou `de` [lon, lat] (a tinta se espalha a partir dali), `rotulo` (o nome por cima: padrão quando é um lugar só), eventos `cor` (a troca de cor na palavra).
- [x] Some no globo, como tudo o que é preso ao mapa, e aparece depois do mergulho.
- [x] A validação explica o erro em português (lugar que não existe, lista, `de`, evento, opacidade, escalonar).
- [x] Só o pedido do quadro-chave do canal no Atlas ensina a pintar. O texto do satélite não muda. A referência (PROJETO.md) explica o Atlas e o `pintar`.
- [x] Testes em `tests/servidor/test_atlas_no_projeto.py` e `tests/motores/test_motor_pintar.py`.
