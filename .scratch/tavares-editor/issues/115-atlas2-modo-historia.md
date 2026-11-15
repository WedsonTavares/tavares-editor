# 115: o Atlas 2.0 no molde do Isso Virou História (o modo história)

**O que construir:** o Atlas 2.0 ganha o modo história. O canal liga o modo, e o vídeo sai praticamente igual ao do Isso Virou História na edição, no roteiro, na ordem das cenas e no gancho. O final continua o nosso.

Pedidos do Wedson (15/11):
- "quero que faça melhorias no nosso, lupa no mapabr [...] evoluir o nosso pra ficar praticamente idêntico a forma de editar, roteiro, a ordem das cenas, gancho, e o final deixe o nosso como está";
- "1. sim [os desenhos de época no lugar dos bonecos fofos], 2. sim [o SEO no molde deles], 3. fica [a marca d'água], 4. sim mas pode variar com no máximo 100s";
- "muito cuidado pra n mexer onde n precisa".

A análise usou 7 Shorts baixados em `Curiosidades do mundo em mapas/melhorias`: quadro a quadro, a transcrição, o som e o SEO dos 78 vídeos do canal. Ela está no histórico da conversa de 15/11 e no HANDOFF.

**O escopo:**
- O modo é uma chave do canal. Ligado no Lupa no Mapa; o Roma em Mapas (também no Atlas 2.0) continua como está.
- O projeto leva `"historia": true` só no Atlas 2.0.
- A rede de segurança garante que o Atlas 2.0 sem o modo e os outros visuais saem iguais, quadro a quadro.

**Status:** feito no código; falta ligar o modo e os 100 s no Lupa no Mapa e fazer o primeiro Short no molde.

- [x] **115a. A chave do modo e as letras:**
  - a chave do modo no canal (a tela, a rota e o projeto);
  - as letras deles, de licença livre: a Alegreya Sans (o título, a legenda, os números, o nome do momento) e a EB Garamond (o ano).
- [x] **115b. O mapa:**
  - o país pintado com a hachura diagonal fina e a borda creme com o fio escuro;
  - o mar azul-marinho e a terra mais escura, medidos nos quadros deles;
  - o satélite sem as linhas das fronteiras e o pé da tela escuro;
  - a legenda deles: a Alegreya Sans ExtraBold 66, as palavras bem separadas, a 65% da tela.
- [x] **115c. O gancho:**
  - o título em duas linhas: a grande em maiúsculas, com a palavra-chave em dourado, e a menor embaixo, palavra por palavra;
  - a legenda não repete o título;
  - a cena da história pronta já no primeiro quadro (a tinta entra em 0,3 s, e o pedido do quadro-chave pede).
- [x] **115d. A linha do tempo** (o elemento `ano`): o ano grande serifado, a régua que anda com o marcador dourado e o nome do momento, fixa no alto e trocando com a história. E o `contador` grande e creme.
- [x] **115e. As fotos de época:** o retrato em moldura dourada (`"forma": "quadro"`) e o alfinete redondo com o aro na cor e a ponta (o padrão do modo).
- [x] **115f. Os desenhos de época** no lugar dos bonecos fofos:
  - o pedido ao ComfyUI no estilo da ilustração de época, sem o adesivo branco nem o balanço;
  - a fila de soldados marchando (`"fila"`);
  - o documento em papel antigo (`documento`);
  - o X vermelho (o `riscar` de sempre) e o círculo de destaque (o `anel` com `"foco"`).
- [x] **115g. O roteiro e a voz:**
  - o molde deles: a pergunta, a tensão, a história em ordem com datas, as viradas com "Mas…", a pergunta com resposta curta e a pergunta repetida perto do fim, com a resposta;
  - até 100 s: 235 palavras no modo, o resto são as pausas;
  - as pausas entre as cenas (depois da pergunta, da resposta curta e da data com vírgula, e antes do "Mas");
  - a música ficou como está: medida, a deles fica uns 8 dB abaixo da voz nas pausas, igual à nossa;
  - o nosso final fica.
- [x] **115i. Os sons do modo história** (15/11, "vi que eles tem sons de dinheiro, quando aparece umas moedas"):
  - medido com a voz separada pelo Demucs: os Shorts deles têm de 2 a 16 efeitos no vídeo inteiro, contra uns 35 por minuto no Atlas 2.0;
  - no modo, sai o clique de cada coisa que entra e o ding; ficam o boom no impacto, o whoosh quando o país muda de lugar ou a câmera viaja longe, e o nosso final;
  - entram os sons de época, da Kenney (CC0): as moedas, a marcha (na fila de soldados), o papel (no documento) e a espada.
- [x] **115j. O ComfyUI mais firme** (15/11, o quadro-chave do vídeo 04 do Lupa falhou no primeiro desenho, com o erro 1450 do Windows):
  - o ComfyUI liga sem a memória travada (`--disable-pinned-memory`);
  - rodar de novo o quadro-chave que falhou no desenho reaproveita o projeto do Claude (o mesmo roteiro, sem reprovação) e refaz só os desenhos;
  - o estilo do desenho de época pede só o assunto (o primeiro teste pôs gente em tudo: o sol virou uma tropa);
  - o registro das figurinhas anota o estilo de cada desenho, e o de outro estilo é refeito em vez de reaproveitado (o
    registro antigo, sem o estilo anotado, conta como o 3D de sempre: fora do modo, nada muda).
- [x] **115h. O SEO do Lupa** no molde deles: título com #Shorts no fim, descrição curta e 4 ou 5 hashtags, sem tags. Os créditos continuam. As pautas a partir dos vídeos deles que mais deram resultado vão para o Wedson escolher (a lista está na conversa de 15/11).
