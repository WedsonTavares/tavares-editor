# 34: Os desenhos que o motor do mapa não tinha

**O que construir:** no Short 03 o assunto era um lago e um túnel, e o motor não tinha como mostrar nenhum dos dois: o lago Fucino não existe no mapa base (secou em 1878), o zoom máximo mostra uns 500 km de largura (o lago tem 16 km) e não há ícone de túnel (a IA usou uma torre de vigia). Os vídeos do Map Extra mostram o problema desenhado: o lago, o corte da montanha, o túnel atravessando.

**Bloqueado por:** nada.

**Status:** done (09/11, no pcprincipal)

- [x] `area`: um lago, pântano ou região desenhada no mapa por pontos [lon, lat] ou por elipse (centro e raios em km), com entrada e os eventos `encolher` e `sumir` (o lago que seca).
- [x] `linha`: túnel, canal, aqueduto, estrada ou rota, desenhada aos poucos; tracejada (subterrânea) e com fluxo (a água correndo).
- [x] `lupa`: o detalhe local num círculo de pergaminho ligado ao ponto do mapa, com escala própria em km, onde cabem área, linha, ícone e rótulo. É o zoom que o mapa base não tem.
- [x] `corte`: o perfil do relevo visto de lado (montanha, lago, vale), com o túnel desenhado aos poucos, a água descendo e rótulos.
- [x] Ícones novos do game-icons.net (CC BY 3.0, com crédito no LICENCA): água, ondas, barragem, comporta, boca de túnel e mina, picareta, balde, cenoura, batata, mosca (febre), banquete, coroa e outros (71 no total; não há pá no game-icons).
- [x] A validação do painel conhece os tipos novos, e o PROJETO.md mostra como usar cada um, com um exemplo do lago Fucino.
