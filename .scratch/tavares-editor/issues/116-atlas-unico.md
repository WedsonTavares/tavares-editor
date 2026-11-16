# 116: um Atlas só, perfeito, e as escolhas sem confusão

**O que construir:** o Atlas 2.0 com o modo história vira o Atlas de todos os canais de mapa (o Lupa no Mapa e o Roma em Mapas), com os ajustes que a análise quadro a quadro do Chile (vídeo 06 do Lupa, 15/11) apontou. As escolhas do vídeo ficam num lugar só, sem repetir.

Pedidos do Wedson (15/11):
- "esse vídeo ficou bem confuso ali, as informações acontecendo na tela junto com a legenda, não gostei. Os quadriculados não gostei, e também ele teve umas pausas ali";
- "faça um padrão global de Atlas aí, com a perfeição, e com os ajustes que a gente fez de ontem para hoje [...] e vamos limpar esse monte de informação de escolha";
- "quero que fique com as animações que combinamos e perfeito";
- "pergaminho eu sei qual que é, satélite eu também. Mas os atlas, junte todos em um só, de forma o atlas 2".

Decisões (15/11): o Atlas novo vale para o Lupa e o Roma; o padrão fica no canal e a exceção no Refazer (some a caixa "Próximo vídeo"); a pintura é a listrinha fina; o ano vem com a ampulheta.

**Status:** feito no código; falta o Wedson conferir a prévia do Chile no Atlas novo.

- [x] **116a. As pausas da fala** (medido no Chile: buraco entre as falas de 0,50 s na mediana, 20 de 27 acima de 0,35 s, até 1,6 s depois das datas; no Isso Virou História, 0,22 s depois de ponto e 0,14 depois de vírgula):
  - no Atlas, o buraco entre as falas é o medido neles (uns 0,2 s), contado da última palavra de uma cena à primeira da seguinte;
  - a pausa do modo é o tempo total (data 0,85; pergunta 0,6; resposta curta 0,5; antes do "Mas" 0,45), não um acréscimo;
  - a conferência da duração conta do mesmo jeito.
- [x] **116b. A pintura sem quadriculado:** o território desenhado à mão (a `area` de campo e de região) sai igual ao país pintado, com a listrinha fina e a borda creme da mesma espessura.
- [x] **116c. A legenda mais baixa:** a 69% da tela (1320 px), fora do centro do mapa e acima da faixa que o YouTube cobre.
- [x] **116d. O ano com a ampulheta:** a ampulheta de época ao lado do ano serifado, com a areia escorrendo, que vira quando o ano muda; o nome do momento embaixo. Um ano não aparece por cima do outro, e o ano não borra quando a câmera anda.
- [x] **116e. Uma informação por vez:** um painel na tela por vez (além da legenda e do ano), o título sozinho, e a faixa da legenda livre (o pedido do quadro-chave e a conferência do desenho).
- [x] **116f. As animações combinadas:** os desenhos de época voltam a se mexer de leve (como os bonecos de antes, sem a emoção), além das que já existem (o título palavra por palavra, a linha do tempo, os retratos, o documento, o foco, a fila que marcha, o contador, o selo, o carimbo, o anel e a aproximação lenta da câmera).
- [x] **116g. Um Atlas só e as escolhas num lugar:**
  - os visuais são Pergaminho, Satélite e Atlas; o Atlas é o Atlas 2.0 com o modo história (o canal no Atlas sai sempre no molde, sem a caixa do modo);
  - o padrão fica no Inspetor do canal; o Refazer escolhe o visual e a duração só daquele vídeo;
  - some a caixa "Próximo vídeo" do Monitor; Short ou Longo se escolhe ao criar o vídeo;
  - o rótulo da duração do canal mostra o 1 minuto e 40 certo.
- [x] **116i. O desenho de época no lugar do ícone** (o Chile refeito, 15/11: as espadas e o navio saíram como uma mancha branca; o pedido do Atlas mandava usar o ícone de barco, e as espadas vieram com a cor branca em cima do contorno branco):
  - no Atlas, o objeto (as espadas, o navio, o canhão, as moedas, a coroa) é a figurinha com `gerar`; o ícone fica para o X e a seta;
  - o painel recusa o outro ícone e devolve o projeto ao Claude, que troca na mesma sessão;
  - a figurinha anda com `mover`, como o ícone (o navio que viaja);
  - a conferência do desenho acusa o painel parado que passa mais de 6 px da borda (o contador do Chile saía 24 px pela direita, com o "s" cortado).
- [x] **116j. Os restos do Atlas antigo** (15/11, pedido do Wedson: "procure mais vestígios aí dos vídeos mais antigos que a gente fazia para não deixar acontecer na nova versão [...] A nova versão deve passar lisa"):
  - no Atlas novo, o pedido sai sem as frases do Atlas antigo (o bonequinho com emoção, o balão, a piada, o navio de ícone, "nada de gravura", a etiqueta vermelha, duas coisas lado a lado); um teste confere que cada frase antiga ainda está no pedido dos outros visuais;
  - a trava recusa a emoção, o balão de fala e o desenho de piada ("cartoon", "3D", "cute", "with eyes");
  - o pedido da etapa Ajustes leva as regras do molde (sem elas, o ícone recusado derrubava o ajuste);
  - o desenho de época perde os pedacinhos soltos que o recorte deixa;
  - o pedido diz que, se a skill do canal pedir o visual antigo (o medalhão, os ícones, o bonequinho, a piada), vale o molde;
  - a ampulheta ficou 30% menor (pedido do Wedson no Chile refeito).
- [ ] **116h.** A suíte completa (com a telinha), o commit e o push; a prévia do Chile no Atlas novo para o Wedson conferir.

O vídeo longo deitado (o 3.0) continua como está até o primeiro longo de verdade (tarefa 101): ele ainda não foi testado no molde novo.
