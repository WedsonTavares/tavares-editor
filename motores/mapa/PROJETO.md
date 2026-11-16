# Projeto do motor do mapa ilustrado (projeto.json)

Referência para escrever o `projeto.json` de um vídeo no estilo mapa ilustrado (formato Vertical, 1080x1920). Os exemplos vêm do Short 01 (Roma e os piratas), que o motor já renderizou.

## Campos do projeto

- `titulo`: o título do vídeo.
- `arquivo_saida`: o nome do MP4 (o painel preenche).
- `voz`: a voz do canal (o painel preenche; não precisa escrever).
- `tema`: o visual do mapa, `pergaminho` (o ilustrado, o padrão) ou `satelite` (o realista). O painel preenche pelo canal; veja "O visual satélite".
- `fps` 30, `respiro_inicial` 0.3, `pausa_entre_cenas` 0.12, `respiro_final` 1.2, `palavras_por_minuto` 165, `legendas` true: use estes valores.
- `laco` (o painel põe `true` em todo Short; não escreva): o Short que recomeça sem a pessoa perceber (12/11). O vídeo acaba 0,35 s depois da última palavra, os últimos 0,4 s se fundem no primeiro quadro, e a música emenda nela mesma, sem sumir nem entrar devagar. O título da S01 que entra até a primeira palavra já está na tela no primeiro quadro, sem entrar nem fazer som, e a música começa 1,5 s depois de a faixa começar a tocar, pulando o silêncio e a batida de abertura que tocariam a cada volta (13/11). Com a abertura no globo, o motor faz sozinho a volta: nos últimos 2,2 s (enquanto a voz diz a ponte), a câmera sai do mapa até o planeta inteiro e gira até o ponto de onde o globo da S01 parte, e o vídeo recomeça girando de volta para o assunto. Para a emenda ficar invisível, a última cena repõe o título da S01.
- `cenas`: a lista de cenas, na ordem da fala.
- `pronuncia` (opcional): os nomes que a voz IA lê errado, com a grafia de pronúncia: `{"Arles": "Árlis"}`. Só a voz usa (palavra inteira, sem diferença de maiúscula); o `texto`, a `fala` e a legenda ficam com a grafia certa.

## Cada cena

- `id`: S01, S02, S03... (na ordem).
- `texto`: a frase como aparece na legenda (números em algarismos: "3 meses").
- `fala`: a mesma frase como a voz lê (números por extenso: "três meses").
- `camera`: [longitude, latitude, zoom]. Zoom 1 mostra o Mediterrâneo inteiro; 2,4 aproxima a Itália. O zoom vai de 0,95 a 8 (acima de 6 a imagem já perde um pouco de nitidez). O mapa de pergaminho cobre de -14 a 46 de longitude e de 0 a 72 de latitude; o satélite, o mundo inteiro (de -180 a 180 e de -85 a 85). A primeira cena precisa de câmera; numa cena sem `camera`, a câmera fica onde estava na cena anterior.
- `elementos`: o que aparece na cena (lista abaixo).
- `luz` (opcional): as cores do mapa no clima da cena (veja "Variedade do cenário"). Sem `luz`, a cena continua a luz da anterior; `"dia"` volta ao mapa de sempre. O projeto também aceita um `luz` para o vídeo todo.
- `ambiente` (opcional): partículas por cima do mapa, só nesta cena: `brasas`, `neve`, `chuva`, `poeira` ou `fumaca`.

## Quando cada elemento aparece (campos `em` e `ate`)

- `":fome"`: quando a palavra "fome" é dita nesta cena (pelo começo da palavra, sem acento).
- `":fome+0.3"`: 0,3 s depois da palavra.
- `"S03"`: no começo da cena S03; `"S03:fim"`: no fim dela; `"S03:rendem+1.0"`: 1 s depois da palavra "rendem" na cena S03.
- `"fim"`: o fim do vídeo. Um número solto conta em segundos a partir do começo da cena.

## Quanto tempo cada elemento fica

- Sem `ate`, o elemento fica até o fim da cena dele. Com `"fica": true`, até o fim do vídeo: só para o que é fundo da história (território, frota, área, linha).
- Painel (cartão, barras, gráfico, pergaminho, medalhão, título, faixa, corte, lupa) sai quando o assunto muda: `ate` na palavra em que a fala passa para outra coisa. Nunca `"ate": "fim"` num painel.
- O motor acerta sozinho três coisas: o cartão, as barras e a lupa que ficariam vazios na tela entram logo antes do primeiro conteúdo deles; o último número das barras e do cartão fica pelo menos 1 s na tela; a lupa e o corte que saem na virada da cena terminam de sair antes de a câmera viajar.

## Layout da tela (1080x1920)

- Título: y de 250 a 420. Faixa (manchete): y de 450 a 600.
- Painéis: entre y 700 e 1250, **um de cada vez**. Para mostrar dois números juntos, use um cartão só com duas linhas.
- Faixa e painel ao mesmo tempo: pelo menos 60 px entre eles, senão parecem um painel só. A lupa já tem uma faixa no título: com lupa na tela, a manchete vai no título dela.
- Texto comprido demais para a tela encolhe sozinho (título e faixa), mas o melhor é frase curta: até uns 20 caracteres por linha no título.
- A legenda é de y 1330 a 1550: nada fica ali. O botão `curtir` já fica logo acima dela.
- Ícones e rótulos no mapa ficam onde o lugar está. Vários no mesmo ponto se escondem: espalhe com `desloc` ou mostre um de cada vez.
- A câmera mostra o lugar de que a cena fala, perto o bastante para ver o que é desenhado. O que é pequeno demais para o mapa (um lago, um túnel, uma ponte) vai numa `lupa` ou num `corte`.
- A câmera muda de enquadramento a cada 8 a 12 s, seguindo a história. Mais de 15 s no mesmo enquadramento deixa o vídeo parado.
- O que aparece na tela é o que a fala diz naquele momento: o número que a fala diz aparece, e todo número na tela é um que a fala diz.

## Abertura e fechamento

- Abertura: o gancho aparece na primeira palavra (o título com a pergunta, ou o número que surpreende), junto do lugar no mapa. Nada de começo parado.
- A abertura é limpa: na primeira cena, só o movimento (o mapa ou o globo indo até o lugar) e o gancho em `titulo` ou `faixa`. Cartão, barras, lupa, corte, medalhão, pergaminho e gráfico entram depois da frase do gancho.
- Fechamento no Short, o laço (12/11): a cena do fecho mostra a resposta; a última cena (a ponte que devolve a pergunta) volta à `camera` da S01 (se a S01 começa no globo, ao ponto de onde o globo dela parte) e repõe o `titulo` da S01, com o mesmo texto e no mesmo lugar, sem painel de cenas anteriores, sem `curtir` e sem `faixa` nova. O motor funde os últimos instantes no primeiro quadro (ver `laco`). No vídeo longo, a última cena termina limpa, sem painel de cenas anteriores, com o número ou a imagem final da história e a câmera abrindo um pouco; se a fala termina com a pergunta para os comentários, ela aparece numa `faixa` curta nessa cena, com `em` na palavra em que é dita.

## Variedade do cenário (tarefa 48)

Pedido do Wedson em 10/11: "está um cenário muito repetitivo, de só um mapinha; junte umas cores, melhore as animações, pode procurar fotos na internet, sem perder o centro do vídeo". O mapa continua o centro; o que muda é o clima em volta dele:

- A luz segue o clima da história. `noite` (azul e escuro: um ataque de surpresa, a fuga), `fogo` (laranja quente: incêndio, saque, cerco), `ouro` (dourado: vitória, riqueza, o auge), `frio` (azulado claro: inverno, fome, a peste), `antigo` (sépia: o passado distante, a lenda), `tempestade` (cinza-esverdeado e escuro: o naufrágio, a ameaça), `guerra` (vermelho: a batalha) e `dia` (o mapa de sempre). Use de 2 a 4 luzes por vídeo, trocando quando o clima muda, e volte ao `dia` quando a história se acalma. A troca é suave, no tempo da viagem da câmera.
- O ambiente reforça a luz numa cena forte: `brasas` com o fogo e a guerra, `chuva` com a tempestade, `neve` com o frio, `poeira` com o ouro e o antigo, `fumaca` depois de uma explosão ou incêndio. De 1 a 3 cenas por vídeo.
- O `impacto` marca o golpe da história (a explosão, a muralha que cai, o choque das frotas): de 1 a 3 por vídeo.
- A `foto` mostra o rosto ou o objeto real de que a fala trata (o busto do protagonista, a moeda, a ruína): no máximo 3 por vídeo.
- A cena seguinte nunca repete a anterior: mude pelo menos uma coisa (o enquadramento, a luz, um painel, um desenho).

```json
{"id": "S07", "texto": "Na madrugada, os navios atacaram o porto.", "camera": [14.2, 40.8, 3.2], "luz": "noite", "ambiente": "fumaca",
 "elementos": [{"tipo": "impacto", "em": ":atacaram"}]}
```

## O visual satélite (tarefa 53)

Pedido do Wedson em 10/11, com uma imagem do Brasil em satélite: "quero o globo com esse nível no começo; se começar moderno, tem que ser moderno no Short todo". Com `"tema": "satelite"` (o painel põe pelo canal):

- O mapa é o mundo como a NASA fotografou (mata, cerrado, deserto, neve, o mar com a profundidade em azul), com as fronteiras finas dos países e dos estados. Vale o mundo inteiro: a câmera vai a qualquer lugar.
- O globo da abertura é a Terra no espaço, com atmosfera azul e estrelas, e mergulha no mesmo satélite do mapa.
- O zoom quer dizer o mesmo do pergaminho (1 mostra uns 50 graus de largura); a imagem é nítida até o nível de país, estado ou região (zoom até uns 5). Detalhe menor (uma cidade, um vale) vai numa lupa.
- O país ou o estado de que a fala trata entra com o `destaque` (abaixo). Fotos em cor (nada de gravura) e as luzes de cor combinam.
- As `zonas` são só do pergaminho (desenhadas para o Mediterrâneo).

## O visual Atlas (tarefa 59)

`"tema": "atlas"` (o visual `atlas`, que o painel põe pelo canal) é o satélite com os países pintados, o visual dos Shorts de geografia do GeoGlobeTales. Vale tudo o que o satélite tem (o mundo inteiro, o globo no espaço, as fotos em cor), e mais o `pintar`: o país ou o estado de que a fala trata entra pintado de cor sólida, com o nome por cima, na palavra que o nomeia. Cada lado da história tem a sua cor viva (o Brasil verde, a Espanha laranja). Quando a história muda de dono, a cor muda num evento; quando ela se espalha de um lugar para outro, a tinta sai de um ponto. O `pintar` só existe neste visual: no pergaminho e no satélite, mostre o país com o `destaque`.

O texto também é o do GeoGlobeTales (tarefa 60), e o painel cuida sozinho de parte dele:

- A legenda sai pequena, branca, como se fala (sem caixa alta e sem pontuação) e sem a palavra em amarelo.
- O `titulo` vira o ano grande deles ("1998"): letra moderna, branca, com sombra suave.
- A `faixa` usa a mesma letra moderna.

Três coisas só existem no Atlas:

- a `etiqueta` de duas cores ("27 anos" na caixa vermelha, "andando" embaixo);
- o `rotulo` com `bandeira`, que é o alfinete da cidade com a bandeira do país;
- o `texto` na `linha`, que é o nome que segue a estrada, ou só as letras ao longo do país.

A linha do Atlas sai limpa, sem a borda de papel.

A câmera do Atlas também anda como a do GeoGlobeTales (tarefa 62):

- A rota que atravessa o mapa leva `seguir` na `linha`: a câmera anda com a ponta enquanto ela se desenha, em vez de pular de cena em cena, e fica no fim da rota até a próxima cena com câmera própria.
- Se a linha ainda se desenha quando a cena seguinte começa, a câmera continua com a ponta e a viagem da cena seguinte sai do fim da rota quando a linha acaba. Se a linha começa enquanto o globo da cena gira, ela espera o globo pousar, e ele pousa no começo dela.
- Os sons são do motor, como os do GeoGlobeTales (tarefa 67; nasceram no Atlas e, desde 12/11, valem também no satélite e no pergaminho): o clique no que aparece (ícone, rótulo, etiqueta, título, figurinha, retrato, foto), o ding no alfinete com bandeira (até dois), o boom no que acende com `brilho` vermelho e no `impacto` (um a cada 6 s), o whoosh na viagem da câmera, no globo, no cartão 3D, no painel que entra e no país que muda de lugar, e o riser no mergulho da câmera. A linha que se desenha e o ajuste sutil de enquadramento ficam em silêncio. Não precisa pôr `som`; `"som": false` tira o som do elemento.
- A rota do personagem é uma só: cada linha começa onde a anterior parou, a do nado também. Se a narração pula um trecho (ele foi da fronteira do Irã até Aktau), o trecho ainda vai na linha; senão, o personagem salta de um lugar para outro.
- A viagem entre cenas demora conforme a distância e se afasta no meio.
- Para um lugar muito longe (mais de uns 45 graus), a viagem vai sozinha pelo globo: afasta, gira e aproxima, como na abertura. Não precisa pôr `globo` para isso.

Os painéis do Atlas (cartão, gráfico, barras, esquema, lupa, corte e a moldura da foto) saem como cartão branco, com texto escuro e letra moderna. O `pergaminho` e o `medalhao` são do visual antigo e não existem aqui: use o `cartao` e o `retrato`.

O brilho do GeoGlobeTales é a opção `brilho` (a cor do halo, em #RRGGBB) no `pintar`, no `icone` e na `linha`. Com ela, a região acende, com o contorno e o nome brilhando, e o ícone e a linha ganham halo. Com `pulsar: true`, o halo pulsa.

Use para o que a fala marca como especial ou perigoso:

- o lugar de que a história trata, aceso em verde, com `opacidade` de uns 0,55;
- o X ou a caveira do perigo, em vermelho pulsando;
- a estrada ou a rota principal.

Sem exagero: um ou dois brilhos por cena.

```json
{"tipo": "pintar", "pais": "Panamá", "cor": "#2ecc40", "opacidade": 0.55, "brilho": "#7dff9a", "rotulo": "Darién", "em": ":darien"}
{"tipo": "icone", "icone": "cross-mark", "pos": [-77.6, 8.0], "tam": 110, "cor": "#ffffff", "brilho": "#ff283c", "pulsar": true, "em": ":perigo"}
```

As transições do Atlas:

- O cartão 3D saiu (13/11, pedido do Wedson: "ao invés dele, o globo continua girando"): não use `cartao_3d`. Para abrir um assunto novo, a cena começa com a volta pelo globo (`"globo": {}`), dentro do limite de globos do vídeo. O `cartao_3d` de um projeto antigo vira essa volta, com a Terra inteira girando.
- O mergulho: quando a câmera aproxima rápido (a próxima cena com zoom bem maior, como da América do Sul até a selva do Darién), o quadro ganha sozinho o borrão do zoom.
- A neblina da cena dramática ("mas qual é o motivo?"): já existe, com `"luz": "tempestade"` ou `"noite"`, `"ambiente": "fumaca"` e o `escurecer`, e o lugar do perigo em vermelho com `brilho` e `pulsar`.

O ritmo é o do GeoGlobeTales: algo muda a cada 1 ou 2 segundos, na palavra que a fala diz. Pode ser o país pintado, a linha andando, um ícone, um rótulo, uma etiqueta, a figurinha ou a câmera indo ao ponto. A conferência do desenho acusa o trecho de mais de 2,5 s sem nada novo.

O Atlas 2.0 (tarefa 87): `"tema": "atlas2"` (o visual `atlas2`, que o painel põe pelo canal ou pelo vídeo) é o Atlas inteiro num globo só. Escreva o projeto como no Atlas: as câmeras, os elementos, as cores e os tempos são os mesmos, e tudo o que esta seção diz do Atlas vale nele. O que muda é só o desenho. O mapa da cena é o próprio globo, e o zoom da câmera vira o tamanho dele na tela. A câmera desce, sobe e gira sem trocar de imagem. O que é preso no mapa (o país pintado, os nomes, as linhas, os ícones) continua na tela durante a viagem, girando com a Terra, e some atrás do horizonte.

O que mais o Atlas 2.0 faz sozinho, como no Short de referência (tarefas 88 a 92):

- A câmera chega e fica parada enquanto a informação entra; a viagem sai antes da cena, depois de a informação anterior ficar um pouco na tela, e chega antes da primeira entrada da cena nova. Não há o avanço lento da câmera durante a cena.
- O `titulo` que a fala diz entra palavra por palavra, junto com a voz, e o nome de um país vem com a bandeira dentro das letras (`"bandeira": false` tira; `"palavra_por_palavra": false` faz o título entrar inteiro). Escreva o título do gancho com as mesmas palavras que a fala diz.
- A voz começa no primeiro quadro, a música fica mais baixa nas pausas e o clique toca no máximo a cada 1,2 s (o ding, o boom e o whoosh continuam).
- O vídeo sai a 60 quadros por segundo (o painel põe no projeto).
- O pedido de like (`curtir`) é o do aplicativo, na lateral direita, com o polegar e o sino 3D (a seção do `curtir`).
- Seis animações só dele: o `contador`, o `selo`, o `contorno`, o `carimbo`, a `miniatura` e o `anel` (as seções estão em Elementos).
- De perto (a câmera bem descida), o preenchimento do país pintado some e o satélite aparece por dentro do contorno, como no "olhe por dentro" da referência; o contorno e o nome ficam, e na subida a pintura volta. Pinte o país na cena de longe; o close mostra o lugar de verdade.
- O `titulo` que a fala não diz (o ano, o nome de um fato) aceita o `complemento`: o texto menor embaixo, entre duas linhas finas ("1879" e "GUERRA DO PACÍFICO").

## O modo história

No Short do Atlas 2.0, sempre (tarefa 116g: o Atlas único da tela é o Atlas 2.0 com o modo história; o painel põe `"historia": true` no projeto). O vídeo longo deitado continua sem ele. O vídeo sai no molde do Isso Virou História: um documentário sério sobre o mapa, com cara de livro de história. O motor muda sozinho:

- o mar fica azul-marinho, a terra um pouco mais escura, o satélite sem as linhas das fronteiras e o pé da tela escuro;
- o país pintado (`pintar`) fica liso, com a hachura fina e a borda creme, e a tinta entra em 0,3 s;
- as letras são a Alegreya Sans (o título, a legenda, os números e os nomes) e a EB Garamond (o ano);
- a legenda fica a 65% da tela e espera o título que a voz lê;
- a `figurinha` não tem o contorno branco nem o balanço;
- o `contador` sai grande e creme.

O que o projeto usa no modo:

- O gancho: o `titulo` é a pergunta da primeira fala, em duas linhas. A primeira linha, grande, tem a palavra-chave em dourado (`destaque`, as palavras; sem ele, a última da linha), e a segunda é menor, com as letras espaçadas. Cada palavra aparece quando a voz a diz.

```json
{"tipo": "titulo", "texto": "Por que a Espanha
não entrou na II Guerra?", "destaque": ["Espanha"], "em": "S01", "ate": "S02"}
```

- A linha do tempo: o `ano` (a seção dele, abaixo), com a ampulheta.
- Uma informação por vez: um painel na tela por vez (o número, o carimbo, o documento, a lupa, o corte), além da legenda e do ano. O título fica sozinho, e o que entra depois dele espera ele sair. A faixa da legenda (de y 1240 a 1400) fica livre. A conferência do desenho acusa o que passar disso.

- As pessoas: o `retrato` com `"forma": "quadro"` é a pintura de época na moldura dourada, ao lado do mapa (`pos` {"x", "y"} na tela; `tam` é a largura, padrão 300). Sem a forma, é o alfinete: a foto redonda com o aro na cor de `borda` (padrão creme) e a ponta encostando no lugar do mapa (`pos` [longitude, latitude]; `tam` padrão 130). No modo, o retrato aparece no lugar, sem entrar grande no meio da tela.

```json
{"tipo": "retrato", "imagem": "Frederick I of Prussia.jpg", "forma": "quadro", "pos": {"x": 290, "y": 720}, "em": ":rei"}
{"tipo": "retrato", "imagem": "Hitler portrait crop.jpg", "pos": [13.4, 52.5], "borda": "#c8283f", "em": ":Hitler"}
```

- Os desenhos: a `figurinha` com `gerar` sai como ilustração de época (o painel pede ao ComfyUI o desenho 2D pintado à mão, no lugar do boneco 3D). Peça a coisa da época ("a prussian grenadier in a blue uniform marching", "an 18th century warship"), sem `emocao`. Com `fila` (o número de cópias), ela vira a fila de soldados marchando para o lado de `marchar` (`"direita"`, o padrão, ou `"esquerda"`), a `velocidade` px por segundo (padrão 70).
- Nada de ícone para objeto (tarefa 116i): as espadas, o navio, o canhão, as moedas e a coroa são `figurinha` com `gerar` ("two crossed steel cavalry sabers", "18th-century Spanish galleon with full sails"), com o `som` da coisa. O ícone de silhueta sai como uma mancha branca, e o navio de ícone sai como desenho de criança; por isso, no modo, o navio nunca é o ícone de barco. O desenho que viaja anda com `mover` (`em`, `para` e `dur`, como o ícone): peça o navio "side view, facing right" e use `"virar": true` quando ele for para a esquerda. O ícone fica só para marcar o mapa: o X (`cross-mark`) e a seta (`arrow-down`). O painel recusa o outro ícone e devolve o projeto para a troca.
- O que é do Atlas antigo não entra no modo (tarefa 116j): a emoção desenhada (`emocao`), o balão de fala (`fala`) e o desenho de piada ("cartoon", "3D", "cute", "with eyes"); os exemplos de figurinha mais abaixo são do Atlas antigo. O painel recusa e devolve o projeto. No modo, o painel acrescenta ao `gerar` o acabamento de época, e não o 3D, e tira do desenho os pedacinhos soltos que o recorte deixa. A ampulheta do ano ficou 30% menor em 15/11 (0,735 vez o tamanho da letra do ano).
- Tarefa 118 (16/11, o vídeo 10, Rio Amazonas): os quadros de cartão do Atlas antigo (`esquema`, `corte`, `lupa`, `cartao`, `grafico`, `barras`) não entram no modo: a explicação acontece no próprio mapa (o rio que alarga com a `area`, a `linha`, o `anel`, o `contador`) ou num desenho de época (`figurinha` com `gerar`, que pode ser a cena inteira). O X (`cross-mark`) sai sempre vermelho. O que a fala nega não aparece (na fala "quase não há gente", nada de casa). O desenho com `mover` é pedido de lado, olhando para a direita, e o motor o vira para o lado em que anda; `"virar": true` inverte, para o desenho que saiu do outro jeito. O começo e o fim de cada fala vêm do som do WAV (o reconhecedor errava o fim em até 0,4 s, e a fala seguinte entrava em cima).

```json
{"tipo": "figurinha", "gerar": "a prussian grenadier in a blue uniform marching", "fila": 6, "tam": 260, "pos": {"x": 540, "y": 1100}, "em": ":exército"}
```

- A lei, o tratado, o decreto: o `documento` (a seção dele, abaixo).

- O lugar pequeno: o `anel` com `"foco": true` é o círculo de destaque, o aro claro parado em volta do lugar (`raio`, padrão 120 px) e o mapa em volta mais escuro (`escuro`, padrão 0,45).

```json
{"tipo": "anel", "pos": [20.5, 54.7], "foco": true, "raio": 110, "em": ":Königsberg"}
```

- Os sons: no modo, o que entra não faz o clique nem o ding (os Shorts deles têm de 2 a 16 efeitos no vídeo inteiro). O som vem da coisa que aparece: `"som": "moedas"` (o dinheiro, o ouro, o preço) ou `"som": "espada"` (a batalha) no elemento. A `figurinha` com `fila` já marcha, o `documento` já faz o barulho do papel, o `carimbo` e o `impacto` continuam o boom, e o país que muda de lugar, o whoosh. Use pouco: de 5 a 15 sons no vídeo inteiro, nos momentos grandes.

- As pausas: o painel põe a pausa entre as cenas (`pausa_depois`): depois da data que abre uma virada (a cena que termina em vírgula, como "Em 1947,"), depois da pergunta, depois da resposta curta e antes do "Mas". Divida as cenas onde a voz respira.

### ano

Só no modo história. A linha do tempo, fixa no alto da tela: a ampulheta de época ao lado do `ano` grande (ela vira quando o ano entra e a areia escorre enquanto o momento dura) e o `nome` do momento em maiúsculas, embaixo. Ponha um por data da fala, depois que o título saiu; cada um fica até o seguinte, e o novo tira o anterior da tela. Com ela na tela, deixe livre a faixa de cima, até y 360. Não tem som.

```json
{"tipo": "ano", "ano": "1740", "nome": "O rei soldado", "em": ":1740", "ate": "S06"}
```

### documento

Só no modo história. A lei, o tratado, o decreto: a folha de papel envelhecido, um pouco torta e dobrada no meio, com o `cabecalho`, o `titulo` serifado, o `subtitulo`, a `data`, o `artigo` (padrão "Artigo I"), as linhas do texto e as `assinaturas` (padrão 4). `larg` em px (padrão 390), `giro` em graus (padrão -2). Entra subindo um pouco, na palavra que o cita, com o som do papel.

```json
{"tipo": "documento", "cabecalho": "Conselho de Controle Aliado", "titulo": "Lei nº 46", "subtitulo": "Abolição do Estado da Prússia", "data": "Berlim, 25 de fevereiro de 1947", "pos": {"x": 300, "y": 760}, "em": ":lei"}
```

O formato deitado, o vídeo longo do 3.0 (tarefa 98): com `"formato": "deitado"` (o painel põe no projeto do vídeo longo; só no Atlas 2.0), a tela é 1920x1080, e tudo do Atlas 2.0 vale nela. O que muda:

- As posições na tela (`pos` {"x", "y"} e `y`) são em 1920x1080: o meio é x 960. O título fica perto de y 210, a legenda perto do pé (y 940; deixe a faixa de y 880 a 1000 livre) e o like, na lateral direita (x acima de 1650).
- A câmera é a mesma: o zoom quer dizer o mesmo, e a tela deitada mostra mais mapa dos lados.
- A foto de época pode ocupar a tela inteira, com `"tela_cheia": true` (só no deitado): ela entra dissolvendo por cima do mapa, com o zoom lento por dentro e a `legenda` pequena no canto de cima. Como no vídeo longo de referência, alterne o mapa e a foto: o mapa mostra onde e quanto, a foto mostra como era.

Os personagens também são os do GeoGlobeTales (tarefa 61), e só existem no Atlas:

- a `figurinha`: a pessoa ou o objeto recortado, com contorno branco;
- o `retrato`: a foto no hexágono, que vira o alfinete da pessoa no mapa.

A foto real vem do Wikimedia Commons, pelo nome do arquivo. O objeto ou o desenho, para a piada ou para dar cara ao lugar, é gerado pelo painel a partir do pedido em inglês.

## O globo (na cena)

A Terra redonda, no mesmo estilo do mapa, para dar imersão. Ela gira e aproxima até a `camera` da cena e mergulha no mapa sem corte. Fica no campo `globo` da cena, não em `elementos`:

- Abertura: `"globo": {"de": [-40, 10]}` na primeira cena. A Terra inteira gira de `de` (o ponto que aparece no começo) até o lugar da história e aproxima. Sem `de`, ela parte um pouco a oeste do lugar.
- Mudança grande de lugar no meio do vídeo: `"globo": {}` na cena que vai para o lugar novo. O mapa se afasta, gira e aproxima no lugar novo. Para lugar perto, quase não afasta.
- `dur`: os segundos da viagem, de 1,5 a 6 (padrão 3,2). O resto da cena segue no mapa.
- Sem exagero: no máximo 3 cenas com globo por vídeo, a abertura e as mudanças grandes de lugar. Lugar vizinho viaja pelo mapa, como sempre.
- Enquanto o globo está na tela, só aparecem os painéis (título, faixa, cartão...) e a legenda; o que é preso ao mapa (ícone, rótulo, área, frota) aparece depois do mergulho. Na abertura, o título com a pergunta vai bem por cima da Terra girando.
- O lugar de chegada é a `camera` da cena e precisa estar no mapa (de -14 a 46 de longitude e de 0 a 72 de latitude).

```json
{"id": "S01", "texto": "Como Roma secou um lago para plantar?", "camera": [13.3, 42.0, 3.0], "globo": {"de": [-40, 10]},
 "elementos": [{"tipo": "titulo", "texto": "UM LAGO SEM SAÍDA", "em": ":roma", "y": 300}]}
```

## A conferência do desenho

Depois que o projeto fica pronto, o motor desenha cada cena em folhas de contato (`quadro-chave/revisao/folha_*.jpg`) e mede o que estraga o vídeo: painéis que se cobrem, ícones escondidos ou empilhados, o que cobre a legenda ou sai da tela, palavra de `em` que a cena não fala (o elemento entra fora de sincronia), régua curta demais para ler, painel que fica por muitas cenas, tela lotada, abertura parada, abertura cheia de painéis, painéis colados um no outro, câmera parada por mais de 15 s, lupa vazia, o que dentro da lupa fica um em cima do outro, em cima da barra de escala ou cortado pela borda, e fechamento sujo. Você recebe as folhas e o relatório e corrige antes da aprovação.

## Elementos

### foto

Foto ou pintura do Wikimedia Commons num quadro de papel (moldura, fita e legenda embaixo), com um zoom lento por dentro. `imagem` é o nome do arquivo no Commons, como aparece na página dele ("Pompey the Great, mid 1st cent. BCE, Ny Carlsberg Glyptotek, Copenhagen (36023583270).jpg"); procure no commons.wikimedia.org. Só serve arquivo em domínio público, CC0, CC BY ou CC BY-SA: o painel confere a licença, baixa para `fotos/` e guarda o crédito, que vai para a descrição. `legenda` (curta, em caixa alta), `y` (padrão 900) ou `pos`, `larg` (padrão 640) e `alt` (padrão pela proporção da foto), `inclinar` (graus), `tratamento`: `cor` (o padrão: a foto com as cores dela, nítida) ou `antigo` (papel e tinta, sépia: só quando a cena é sobre uma gravura ou pintura antiga). É um painel: um por vez, entre y 700 e 1250, e sai com `ate` quando o assunto muda. De 1 a 3 por vídeo: pelo menos uma, e no máximo 3 (o mapa continua o centro). Se o nome não existir no Commons ou a licença não servir, o painel devolve o motivo e até 3 nomes parecidos para trocar na hora.

A foto demonstra o fato que a fala conta naquele momento (pedido do Wedson em 10/11: "nada de fotos muito antigas, uma coisa que faça sentido com o vídeo, demonstrações do fato que está sendo narrado"):
- Mostra a coisa exata de que a fala trata, e não uma parecida: o óculo do Panteão visto de dentro quando a fala é do óculo, o galeão (uma réplica fotografada, o modelo de museu) quando a fala é do galeão, o trecho da Via Ápia que ainda existe.
- Prefira, nesta ordem: a foto atual e colorida do lugar, da obra ou da peça; a reconstrução, a maquete ou o desenho técnico que mostra como funcionava; a pintura ou a gravura de época, só quando o fato é sobre ela. Nada de foto preto e branco, escura, borrada ou pequena.
- Entra na palavra que nomeia a coisa (`em`) e sai quando a fala muda de assunto (`ate`). A `legenda` diz o que é ou o número que a fala dá ("O ÓCULO: 9 M", "GALEÃO ESPANHOL").
- Antes de escolher, abra a página do arquivo no Commons e confira a descrição: o que mostra, se é colorida e o tamanho (pelo menos 1000 px de largura).

No vídeo longo deitado, `"tela_cheia": true` põe a foto na tela inteira, sem o quadro de papel (a seção do formato deitado, no Atlas 2.0).

```json
{"tipo": "foto", "imagem": "Pompey the Great, mid 1st cent. BCE, Ny Carlsberg Glyptotek, Copenhagen (36023583270).jpg",
 "legenda": "POMPEU, O GRANDE", "em": ":pompeu", "ate": ":lei", "y": 900}
```

### destaque

O contorno de um país ou de um estado, branco com brilho, correndo em volta da fronteira (`entrada`, em segundos, padrão 1,4), com um véu claro por dentro depois que fecha. `pais`: o nome em português ("Brasil", "França", "Estados Unidos") ou o código ("BRA"); `estado`: o nome do estado ou província ("Bahia", "Texas"), com o `pais` quando o nome se repete. `cor` (padrão branco; amarelo `#ffd84d` para o segundo destaque), `larg` (padrão 5), `veu` (de 0 a 0,3; padrão 0,05). Vale nos dois visuais. Entra na palavra que nomeia o lugar e sai quando o assunto muda.

```json
{"tipo": "destaque", "pais": "Brasil", "em": ":brasil", "ate": "S03"}
```

### pintar

Só no visual Atlas. O país pintado de cor sólida sobre o satélite, com o nome em branco por cima, como nos Shorts do GeoGlobeTales. São as fronteiras de hoje (as mesmas do `destaque`): o território de outra época vai com `area` ou `linha`.

- O lugar: `pais` ("Brasil", "França", "Estados Unidos" ou o código "BRA"), `paises` (lista, para pintar vários de uma vez) ou `estado`/`estados` (com o `pais` quando o nome se repete).
- `cor` (padrão verde `#3fbf3f`; use cores vivas e diferentes para cada lado), `opacidade` (de 0,2 a 1; padrão 0,92, quase liso), `larg` do contorno (padrão 3).
- A entrada: `entrada` (segundos, padrão 0,8) faz a tinta aparecer; com `de` ([longitude, latitude]), a tinta se espalha a partir desse ponto no mesmo tempo (use uns 2 segundos). `escalonar`: os segundos entre um lugar da lista e o seguinte (de 0 a 3), para pintar um a um.
- `rotulo`: o nome por cima (padrão quando é um lugar só; `false` tira; um texto troca o nome). `tam` (padrão 54) e `rotulo_em` ([longitude, latitude]) quando o meio do país não é um bom lugar.
- `eventos`: `{"tipo": "cor", "em": ..., "cor": "#e07b1a", "dur": 0.6}` troca a cor na palavra (o dono que muda).
- `{"tipo": "mover", "em": ..., "para": [longitude, latitude], "girar": 50, "dur": 1.8}` solta o país e o leva até o ponto, no tamanho real em km no lugar novo, com o nome junto. É a comparação de tamanho do GeoGlobeTales ("o Chile iria de Londres a Bagdá"). `girar` é em graus, e o positivo gira para a esquerda (anti-horário). A câmera tem de mostrar o caminho e a chegada, com um zoom baixo ou uma cena com `camera` no destino. No Brasil, compare com o que o brasileiro conhece: o país em cima do Brasil, ou o Brasil levado até a Europa.
- Fica até o fim da cena; `fica` deixa até o fim do vídeo, `ate` tira antes. Some no globo e volta depois do mergulho.

```json
{"tipo": "pintar", "pais": "Brasil", "cor": "#3fbf3f", "em": ":brasil", "fica": true,
 "eventos": [{"tipo": "cor", "em": "S05:independente", "cor": "#ffd84d"}]}
{"tipo": "pintar", "paises": ["Argentina", "Chile", "Peru"], "cor": "#e07b1a", "em": ":vizinhos", "escalonar": 0.15, "rotulo": false}
{"tipo": "pintar", "pais": "Espanha", "cor": "#e07b1a", "de": [-3.7, 40.4], "entrada": 2.0, "em": ":espanha"}
```

### etiqueta

Só no visual Atlas. A etiqueta de duas cores do GeoGlobeTales: `texto` numa caixa colorida (`cor`, padrão vermelho `#d7263d`) e, se houver, o `complemento` em branco logo embaixo, um pouco para a direita. Ela vem meio inclinada (`inclinar` em graus, padrão -4; 0 deixa reta) e entra pulando. Vai perto do lugar (`pos` [longitude, latitude]) ou na tela (`pos` {"x", "y"}, ou `y`); `tam` (padrão 48). Serve para o número que surpreende ("27 anos", "106 km") e para o nome curto de um fato.

```json
{"tipo": "etiqueta", "texto": "27 anos", "complemento": "andando", "pos": [25.0, 50.0], "em": ":anos"}
```

### contador

Só no visual Atlas 2.0 (tarefa 89). O número que sobe de `de` (padrão 0) até `valor` em `dur` segundos (padrão 1,2; de 0,3 a 4), em letra grande e branca, com o `prefixo` e o `sufixo` ("400 km") e, se houver, a `legenda` pequena embaixo ("de costa"). Quando chega, ele dá uma batidinha e toca o ding. O número sai em português ("3.800", "2,5"); `casas` (0, 1 ou 2) são as casas depois da vírgula. Vai na tela (`pos` {"x", "y"}, ou `y`, padrão 760) ou perto do lugar (`pos` [longitude, latitude]); `tam` (padrão 76), `cor`. Serve para o número que impressiona, na palavra que o diz.

```json
{"tipo": "contador", "valor": 400, "sufixo": " km", "legenda": "de costa", "pos": {"x": 260, "y": 900}, "em": ":400", "dur": 1.2}
```

### selo

Só no visual Atlas 2.0 (tarefa 89). A bandeira redonda do país (`pais`, o mesmo nome do `pintar`), com aro branco e sombra, presa no meio do país (ou em `pos` [longitude, latitude]) e girando com o globo. Entra pulando, com um clique. `"nome": true` põe o nome do país embaixo (ou um texto: `"nome": "Chile"`); `tam` (padrão 104). Serve para o país que entra na história.

```json
{"tipo": "selo", "pais": "Bolívia", "nome": true, "em": ":Bolívia"}
```

### contorno

Só no visual Atlas 2.0 (tarefa 89). O contorno que se desenha em volta do país ou do estado (`pais`, `paises`, `estado`, `estados`, como no `pintar`) em `dur` segundos (padrão 1; de 0,3 a 4), em dourado com brilho (`cor`, padrão `#ffc846`; `largura`, padrão 6), preso no mapa. Depois de desenhado, ele fica até sair. Serve para o "olhe este lugar" e para mostrar a forma de um país antes de pintá-lo. Não tem som.

```json
{"tipo": "contorno", "pais": "Bolívia", "em": ":mapa", "dur": 1.0}
```

### carimbo

Só no visual Atlas 2.0 (tarefa 89). O texto que bate na tela como um carimbo: entra grande, cai no lugar em 0,18 s e treme, com o boom. `texto` em letra grande (`tam`, padrão 92) e, se houver, o `complemento` menor embaixo, dentro de uma moldura arredondada, na `cor` (padrão vermelho `#e6322d`), inclinado (`inclinar` em graus, padrão 8). Vai na tela (`y`, padrão 520, ou `pos`). Serve para o fato que fecha uma ideia ("DIA DO MAR", "PROIBIDO"); no máximo um a cada 6 segundos, porque o boom se repete pouco.

```json
{"tipo": "carimbo", "texto": "DIA DO MAR", "complemento": "23 DE MARÇO", "em": ":Dia", "y": 520}
```

### miniatura

Só no visual Atlas 2.0 (tarefa 89). A régua brasileira do Short de referência: o estado ou o país em miniatura, pintado de amarelo com a borda branca (`cor`, padrão `#ffd64d`), com o `texto` embaixo ("≈ Pernambuco + Alagoas"). Os lugares vêm como no `pintar` (`pais`, `paises`, `estado`, `estados`; no máximo 4) e ficam juntos, na posição de verdade de um em relação ao outro, com `largura` px (padrão 220). Vai na tela (`pos` {"x", "y"}, ou `y`, padrão 1000), ao lado do número que ela compara. Serve para dar tamanho a uma área: "120 mil km², quase Pernambuco e Alagoas juntos".

```json
{"tipo": "miniatura", "pais": "Brasil", "estados": ["Pernambuco", "Alagoas"], "texto": "≈ Pernambuco + Alagoas", "pos": {"x": 820, "y": 1050}, "em": ":Pernambuco"}
```

### anel

Só no visual Atlas 2.0 (tarefa 89). Ondas que crescem e somem em volta de um ponto do mapa (`pos` [longitude, latitude]), presas no globo, até o elemento sair: `ondas` (padrão 2), `periodo` (segundos de cada onda, padrão 1,1), `raio` (o começo, padrão 60 px), `cresce` (quanto a onda cresce, padrão 260 px), `cor` (padrão branca). Serve para apontar um lugar pequeno (um lago, uma cidade, uma ilha) sem cobrir o mapa. Não tem som.

```json
{"tipo": "anel", "pos": [-69.3, -15.9], "em": ":Titicaca"}
```

### figurinha

Só no visual Atlas. A figurinha do GeoGlobeTales: a pessoa ou o objeto recortado, com contorno branco e sombra, que entra e balança de leve.

- A imagem vem de um destes jeitos:
  - `imagem`: o nome do arquivo no Wikimedia Commons ("Karl Bushby 2014.jpg"), para a pessoa ou a coisa real. O painel confere a licença, como na `foto`, e recorta.
  - `gerar`: o pedido do desenho em inglês, para o objeto que a fala cita (o ouro, a coroa, o sol, as espadas), o objeto da piada ou o desenho com cara. O painel desenha no ComfyUI (FLUX) e recorta. Exemplos: "a pile of gold coins", "a golden royal crown", "a cartoon red chili pepper". Descreva só a coisa: o painel acrescenta a todo pedido o mesmo acabamento (3D, cores vivas, luz suave, fundo branco), para as figurinhas do vídeo combinarem entre si (13/11). O mesmo `gerar` repetido é desenhado uma vez só; no máximo 12 desenhos diferentes por vídeo.
- `riscar`: a palavra em que o X vermelho entra por cima da figurinha, para dizer que falta algo ("sem ouro à vista": `"riscar": ":ouro"`), como no `icone`.
- O objeto que a fala cita é figurinha, e não `icone`: a silhueta chapada do ícone fica fora do estilo dos bonequinhos (13/11). O ícone só marca o mapa: o X do obstáculo, o alfinete, a seta.
- `emocao` e `emocao_em`: o bonequinho mostra o que sente, na palavra de `emocao_em` (13/11). A cara vem do próprio desenho: o `gerar` repete o pedido do bonequinho mudando só a expressão ("angry", "crying", "happy", "giving a thumbs up", "surprised", "confused"). O motor mexe a figura de leve e põe um efeito pequeno em volta, que dura 1,8 s e some sozinho, sem tirá-la do lugar:
  - `raiva`: treme rápido, fica um pouco vermelho e solta duas fumacinhas;
  - `choro`: abaixa a cabeça e solta lágrimas;
  - `alegria`: dá dois pulinhos com brilhos em volta;
  - `joinha`: dá um pulinho e a mãozinha de joinha entra ao lado, com um clique;
  - `susto`: dá um salto curto, com o "!" em cima;
  - `duvida`: inclina a cabeça, com o "?" em cima.

  No máximo uma emoção por cena, e só onde a fala pede (o povo que reclama, quem perde tudo, quem comemora). Sem `emocao_em`, a emoção vem logo depois da entrada.
- `pos` ([longitude, latitude] ou {"x", "y"}; padrão no meio, embaixo) e `tam` (a altura em px, padrão 520). Presa na tela ({"x", "y"}, sem `pos` ou em `tela_cheia`), ela aparece também por cima do globo, na palavra; presa no mapa, espera o globo pousar.
- A entrada (`entrada_tipo`): `pulo` (o padrão), `desliza` (de fora da tela; `de_lado`: "esquerda" ou "direita") ou `surge`. `virar` espelha; `movimento` (padrão 1; 0 tira o balanço); `contorno` (padrão 8).
- `nome`: o nome em branco com a seta desenhada à mão apontando para a figura (`nome_lado`: "esquerda", o padrão, ou "direita").
- `fala`: o balão branco que sai da figura, com `fala_em` (o tempo; padrão logo depois da entrada). Use para a tirada curta, até 2 por vídeo.
- `tela_cheia`: a foto original ocupa a tela inteira, e a pessoa recortada dela ganha o contorno no mesmo lugar. É a apresentação da pessoa, como o "Karl Bushby". Só com `imagem` do Commons.

```json
{"tipo": "figurinha", "imagem": "Karl Bushby 2014.jpg", "tela_cheia": true, "nome": "Karl Bushby", "em": ":karl"}
{"tipo": "figurinha", "gerar": "a cartoon red chili pepper, 3D render, plain white background", "pos": [-71.0, -33.0],
 "tam": 700, "nome": "Pimenta", "em": ":chile"}
{"tipo": "figurinha", "imagem": "Karl Bushby 2014.jpg", "pos": {"x": 540, "y": 1150}, "fala": "Só volto para casa a pé", "em": ":promessa"}
{"tipo": "figurinha", "gerar": "a cartoon French flag character with eyes, angry", "pos": {"x": 540, "y": 1000},
 "em": ":frança", "emocao": "raiva", "emocao_em": ":reclamam"}
```

### retrato

Só no visual Atlas. O retrato do GeoGlobeTales: a foto (`imagem`, do Commons) num hexágono de ponta para cima (`forma`: `hexagono`, o padrão, ou `circulo`) com borda branca, preso ao lugar (`pos` [longitude, latitude]).

- Entra grande no meio da tela e encolhe até o lugar em `entrada` segundos (padrão 0,9). `grande: false` faz ele só aparecer no lugar.
- `tam`: o tamanho no lugar, padrão 120; `tam_grande`, padrão 420.
- Com `caminho` (2 ou mais [longitude, latitude]) e `andar` ({"em": ..., "dur": ...}), ele anda pela rota. Para andar junto com uma `linha`, use os mesmos pontos e o mesmo tempo.
- `fala`: o balão, como na figurinha.

```json
{"tipo": "retrato", "imagem": "Karl Bushby 2014.jpg", "pos": [-70.9, -53.2], "em": ":homem", "fica": true,
 "caminho": [[-70.9, -53.2], [-70.6, -33.4], [-77.0, -12.0]], "andar": {"em": ":andou", "dur": 3.0}}
```

### impacto

O mapa treme e a tela pisca na palavra (`em`). `forca` (padrão 1), `dur` (segundos do tremor, padrão 0,6), `cor` do clarão (padrão creme), `"flash": false` só treme, `som` (padrão `impacto`; `false` tira).

```json
{"tipo": "impacto", "em": ":explode"}
```

### territorio

Pinta um território no mapa (camadas disponíveis: roma_67ac). `fica`: continua até o fim; `entrada`: segundos do efeito de entrada.

A camada é o mapa político de uma época: `roma_67ac` é Roma em 67 a.C. (sem a Gália, o Egito e a Britânia). Pinte só quando a cena fala dessa época, e com a cor de quem a cena fala. Noutra época, mostre o lugar com `rotulo`, `area` ou `linha`, sem pintar território.

```json
{"tipo": "territorio", "camada": "roma_67ac", "fica": true, "entrada": 0.6}
```

### frota

Grupo de navios (`tipo_navio`: pirata, romano ou cargueiro), espalhados perto da câmera ou em `pontos`. Aceita `eventos` (esmaecer, limpar, juntar, sumir).

```json
{"tipo": "frota", "tipo_navio": "pirata", "n": 80, "semente": 11, "em": "S01+0.2", "espalhar": 1.8, "fica": true, "tam": 44, "ate": "S15:rendem+1.0", "eventos": [{"tipo": "esmaecer", "em": "S06", "ate": "S06:fim", "alfa": 0.25}, {"tipo": "esmaecer", "em": "S16", "ate": "fim", "alfa": 0.0}, {"tipo": "limpar", "em": "S13:fecha", "dur": 3.2, "lon_de": -6, "lon_ate": 19.5}, {"tipo": "juntar", "em": "S14:fogem", "dur": 2.4, "para": [32.25, 36.12], "raio": 0.75, "so_leste_de": 19.5}, {"tipo": "sumir", "em": "S15:rendem", "dur": 0.6}]}
```

### zonas

As 13 zonas do Mediterrâneo, acendendo uma a uma (`passo` em segundos). Aceita `eventos` (pulsar, limpar).

```json
{"tipo": "zonas", "em": ":divide", "passo": 0.2, "ate": "S13:fim", "saida": 0.8, "z": 3, "eventos": [{"tipo": "pulsar", "em": "S12:juntas", "dur": 1.6}, {"tipo": "limpar", "em": "S13:fecha", "dur": 3.2, "lon_de": -6, "lon_ate": 19.5}]}
```

### titulo

Texto grande no alto da tela (`y` em pixels da tela 1080x1920).

```json
{"tipo": "titulo", "texto": "3 MESES?", "em": ":meses", "y": 300, "tam": 150}
```

No Atlas 2.0, o título que a fala diz entra palavra por palavra, e o que ela não diz aceita o `complemento` embaixo:

```json
{"tipo": "titulo", "texto": "1879", "complemento": "GUERRA DO PACÍFICO", "em": ":Guerra", "y": 300}
```

### faixa

Faixa vermelha com texto curto, no estilo de manchete.

```json
{"tipo": "faixa", "texto": "FOME", "em": ":fome", "y": 520, "tam": 56}
```

### rotulo

Texto preso a um ponto do mapa (`pos` [longitude, latitude]; `desloc` em pixels).

```json
{"tipo": "rotulo", "texto": "ROMA", "pos": [12.48, 41.89], "desloc": [0, 92], "em": ":roma+0.15"}
```

Só no visual Atlas, o alfinete do GeoGlobeTales: com `bandeira` (o país, pelo mesmo nome do `pintar`: "Reino Unido", "Peru") ou `alfinete: true` (sem bandeira), o rótulo vira um ponto branco no lugar e, em cima dele, a bandeira e o nome em branco, ligados por uma haste. `desloc` (padrão [0, -46]) leva o nome para longe do ponto; `tam` (padrão 34).

```json
{"tipo": "rotulo", "texto": "Londres", "bandeira": "Reino Unido", "pos": [-0.13, 51.5], "em": ":londres"}
```

### icone

Ícone (adesivo) num ponto do mapa. `cor` em hexadecimal; aceita `mover`, `pulsar`, `riscar` e `som`. No visual Atlas (fora do modo história, em que o navio é a figurinha), o ícone de barco (`caravel` ou `galleon`, `cargo-ship`, `fishing-boat`, `sailboat`) vira um navio desenhado (caravela, cargueiro, pesqueiro ou veleiro), no estilo das figurinhas: com `mover`, ele anda virado para o lado em que vai e deixa espuma atrás; parado, joga de leve na água (`"virar": true` o vira para a esquerda). Depois de entrar, ele balança de leve sozinho (sobe e desce uns pixels e inclina um pouco, cada um no seu ritmo, como os navios na água); `movimento` muda a força: `0` deixa parado, `0.5` mais calmo, `2` o dobro.

```json
{"tipo": "icone", "icone": "greek-temple", "pos": [12.48, 41.89], "tam": 120, "cor": "#a8261f", "em": ":roma"}
```

### seta

Seta animada de um ponto a outro do mapa; `curva` entre -0,5 e 0,5. `de` e `para` também aceitam um ponto da tela, `{"x": 840, "y": 1150}`, para apontar algo que não está no mapa (um cartão, um gráfico). A régua só aceita pontos do mapa.

```json
{"tipo": "seta", "de": [14.2, 37.45], "para": [12.29, 41.75], "em": ":sicilia+0.2", "cor": "#c8962e", "larg": 10, "curva": -0.2}
```

### regua

Régua que mede uma distância entre dois pontos do mapa, com o texto da medida.

```json
{"tipo": "regua", "de": [-5.4, 36.0], "para": [36.0, 36.6], "texto": "4.000 KM", "em": ":quase", "dur": 1.4, "desloc_y": -40}
```

### cartao

Cartão com linhas de números (ícone, número que conta, rótulo).

```json
{"tipo": "cartao", "em": "S10", "ate": ":dia", "y": 900, "linhas": [{"icone": "galley", "numero": 500, "rotulo": "NAVIOS", "em": ":500"}, {"icone": "pikeman", "numero": 120000, "rotulo": "SOLDADOS", "em": ":120.000", "forte": true}, {"icone": "cavalry", "numero": 5000, "rotulo": "CAVALEIROS", "em": ":5.000"}]}
```

### grafico

Gráfico de preço que sobe e depois cai (`queda`: quando começa a cair).

```json
{"tipo": "grafico", "em": ":dia", "queda": ":cai", "y": 900, "titulo": "PREÇO DA COMIDA"}
```

### medalhao

Retrato em medalhão com o nome de uma pessoa (`pos` em pixels da tela).

```json
{"tipo": "medalhao", "nome": "POMPEU", "pos": {"x": 540, "y": 1000}, "em": ":pompeu"}
```

### pergaminho

Pergaminho com texto (lei, decreto, data); `pos`, `larg` e `alt` em pixels da tela.

```json
{"tipo": "pergaminho", "texto": "LEX GABINIA\n67 a.C.", "pos": {"x": 540, "y": 560}, "em": ":gabinia", "larg": 520, "alt": 230}
```

### barras

Comparação em barras horizontais (`frac` de 0 a 1).

```json
{"tipo": "barras", "em": "S18", "y": 520, "ate": "fim", "barras": [{"rotulo": "PRAZO DA LEI", "valor": "3 ANOS", "frac": 1.0, "em": ":3"}, {"rotulo": "POMPEU", "valor": "< 3 MESES", "frac": 0.083, "em": ":precisou", "cor": "#3c7846"}]}
```

### escurecer

Escurece o mapa atrás dos elementos para dar destaque (`forca` de 0 a 1).

```json
{"tipo": "escurecer", "em": "S09", "ate": "S10:fim", "forca": 0.5, "z": 4.5}
```

### curtir

O botão de like (regra do pedido de like da skill): no meio do vídeo, sem fala, na cena logo depois do primeiro momento de valor, com `em` numa palavra dessa cena. Desde 12/11 ele leva o som dele (o pop na entrada e, no clique, o clique com o ding, um para o CURTIR e outro para o INSCREVA-SE): não use `"som": false` no Short. O Short termina no fecho da história, sem botão no fim (12/11); só o vídeo longo, que tem a frase falada do like, leva um segundo botão nela, com `em` na palavra do like como está no `texto` dessa cena (por exemplo `":like"`). Entra com um pop, leva um clique que muda a cor e, logo depois, entra ao lado o INSCREVA-SE vermelho, que leva o próprio clique e vira INSCRITO (como no YouTube); `"inscrever": false` deixa só o CURTIR. Dura `dur` segundos (padrão 2,4 com a inscrição e 1,6 sem), sem passar do fim da cena. Fica logo acima da legenda; aceita `y` (pixels da tela) ou `pos`, `texto` (padrão "CURTIR"), `tam`, `cor` (a cor depois do clique), `som` (`false` tira o pop e o clique) e `volume`. O Short 01 não tem botão: o exemplo abaixo é de referência.

No Atlas 2.0 (tarefa 95), o botão é o do aplicativo, na lateral direita: os botões redondos de curtir e de se inscrever, um embaixo do outro, com o polegar e o sino 3D. Eles entram deslizando pela direita; a mãozinha 3D toca o de curtir (o círculo fica vermelho com uma onda, e o polegar pula com o "+1") e depois o de se inscrever (o sino toca), e eles saem deslizando. Os campos são os mesmos; `y` é a altura do botão de curtir (padrão 930), e `dur` tem padrão 2,55 com a inscrição e 1,7 sem.

```json
{"tipo": "curtir", "em": ":like"}
```

### area

Lago, pântano, campo ou o contorno de um lugar pequeno, desenhado no mapa. Por `elipse` (centro, `raios_km` [leste-oeste, norte-sul], `angulo` em graus, `irregular` de 0 a 0,3 para a margem não sair redonda demais) ou por `pontos` ([longitude, latitude], 3 ou mais). `estilo`: `agua` (padrão, com ondinhas), `lama`, `campo` (listras de plantação) ou `regiao` (cor translúcida). Eventos: `encolher` (com `para`, a fração do tamanho, e `rumo`, o ponto para onde ele recua), `crescer` e `sumir`, cada um com `em` e `dur`. Um lago de 16 km some no mapa da Itália: ele vai numa `lupa`.

```json
{"tipo": "area", "elipse": {"centro": [13.55, 41.98], "raios_km": [9, 6], "angulo": 10}, "em": ":lago", "fica": true,
 "eventos": [{"tipo": "encolher", "em": "S14:encolhe", "para": 0.4, "dur": 2.0}, {"tipo": "sumir", "em": "S19:desaparece", "dur": 1.5}]}
```

### linha

Túnel, canal, aqueduto, estrada ou rota, desenhada aos poucos (`dur`) pelos `pontos` (do mapa ou da tela, 2 ou mais; com 3 ou mais a linha sai curva, como feita à mão). `tracejada`: por baixo da terra (o túnel). `fluxo`: `{"em": ..., "cor": ...}` faz a água correr por ela. `ponta`: seta no fim. `cor` e `larg`.

```json
{"tipo": "linha", "pontos": [[13.44, 41.98], [13.40, 41.985], [13.36, 41.99]], "em": ":tunel", "dur": 1.6, "tracejada": true,
 "fica": true, "fluxo": {"em": "S13:explode"}}
```

Só no visual Atlas: `texto` escreve o nome ao longo da linha, cada letra virada com o caminho e aparecendo quando a linha passa por ela (`tam_texto`, padrão 40). Os `pontos` vão no sentido da leitura. Com `so_texto`, a linha não aparece, e as letras se espalham pelo caminho inteiro: é o "LOOOOONGO" ao longo do Chile.

Só no visual Atlas: `seguir` faz a câmera andar com a ponta da linha enquanto ela se desenha. Use na rota de uma viagem (a caminhada, a estrada, o navio), com `dur` longo (de 2 a 6 segundos) e `fica`. Pontos do mapa, no sentido da viagem. `true` mantém o zoom da cena; um número (de 1 a 8) é o zoom enquanto segue (mais baixo mostra mais do caminho em volta). Quando a linha acaba, a câmera fica no fim da rota até a próxima cena com `camera`, e a viagem sai de lá. Para o `retrato` andar junto, use os mesmos pontos no `caminho` e o mesmo tempo no `andar`.

```json
{"tipo": "linha", "pontos": [[-70.9, -53.2], [-70.6, -33.4], [-77.0, -12.0], [-79.5, 9.0]], "cor": "#ffd84d", "larg": 9,
 "em": ":subiu", "dur": 4.0, "fica": true, "seguir": 1.4}
```

```json
{"tipo": "linha", "pontos": [[-72.5, -42.0], [-70.5, -22.0], [-79.5, -4.0]], "texto": "Rodovia Pan-Americana", "cor": "#ffd84d", "em": ":estrada"}
{"tipo": "linha", "pontos": [[-73.5, -50.0], [-71.0, -30.0], [-70.3, -18.0]], "texto": "LOOOOONGO", "so_texto": true, "dur": 1.2, "em": ":comprido"}
```

### lupa

O detalhe que o mapa base não mostra (um lago, um túnel, uma ponte, uma batalha num vale): um círculo de pergaminho na tela, ligado ao ponto do mapa por um traço, com escala própria. `centro` [longitude, latitude] e `km` (a largura do detalhe, de lado a lado: 40 a 60 km para um lago como o Fucino). `pos` ou `y` na tela, `raio` em pixels (padrão 330), `titulo` (numa faixa em cima) e a barra de escala (`"escala": false` tira). Dentro dela vão `area`, `linha`, `icone`, `rotulo`, `seta` e `regua`, com as mesmas regras (as posições em longitude e latitude, na escala da lupa). Sem `em`, o que está dentro entra com a lupa; sem `ate`, sai com ela. O que vai dentro fica perto do `centro`, um longe do outro e longe da barra de escala (embaixo, no meio). É um painel: um por vez.

```json
{"tipo": "lupa", "centro": [13.55, 41.98], "km": 50, "y": 900, "titulo": "LAGO FUCINO", "em": ":fucino", "ate": "S08:fim",
 "elementos": [{"tipo": "area", "elipse": {"centro": [13.55, 41.98], "raios_km": [9, 6]}},
               {"tipo": "icone", "icone": "mountaintop", "pos": [13.40, 42.03], "tam": 80},
               {"tipo": "linha", "pontos": [[13.44, 41.98], [13.36, 41.99]], "em": ":tunel", "tracejada": true},
               {"tipo": "rotulo", "texto": "VALE DO LIRI", "pos": [13.30, 41.95]}]}
```

### corte

O lugar visto de lado (o "corte" do terreno), para mostrar por que a água não sai, onde o túnel passa, a altura de uma muralha. Coordenadas de 0 a 1: x da esquerda para a direita, y de baixo para cima. `relevo`: as alturas do chão, da esquerda para a direita (2 ou mais). `agua`: trechos com `de`, `ate` e `nivel`, e `baixar` (`em`, `para`, `dur`) para o nível descer. `tunel`: `de` e `para` [x, y], `em`, `dur` e `fluxo` (`em`) para a água correr. `rotulos`: `x`, `y`, `texto` e `em`. `titulo`, `y` (padrão 960), `larg` e `alt`. É um painel: um por vez.

```json
{"tipo": "corte", "titulo": "A MONTANHA NO CAMINHO", "em": ":montanha", "ate": "S12:fim",
 "relevo": [0.3, 0.32, 0.35, 0.6, 0.9, 0.85, 0.55, 0.25, 0.18],
 "agua": [{"de": 0.0, "ate": 0.36, "nivel": 0.5, "baixar": {"em": "S13:explode", "para": 0.36, "dur": 2.0}}],
 "tunel": {"de": [0.3, 0.37], "para": [0.86, 0.2], "em": "S09:tunel", "dur": 1.6, "fluxo": {"em": "S13:explode"}},
 "rotulos": [{"x": 0.16, "y": 0.75, "texto": "LAGO"}, {"x": 0.55, "y": 0.97, "texto": "MONTE SALVIANO"}, {"x": 0.9, "y": 0.45, "texto": "VALE"}]}
```

### esquema

O funcionamento desenhado e animado (pedido do Wedson em 10/11, no Short 17: "senti falta de ilustrações animadas nas explicações; a partir do segundo 5, ilustrações bonitinhas de como funcionava"). É a planta ou o corte de uma obra ou de um sistema (as portas e os corredores do Coliseu, o ingresso que leva ao setor, a escada por dentro, as camadas de uma estrada, o cano do aqueduto), num painel de papel como o do corte. A lupa e o corte são de geografia; o esquema é do mecanismo. É um painel: um por vez, `titulo`, `y` (padrão 960), `larg` (padrão 940) e `alt` (padrão 680). Coordenadas de 0 a 1, como no corte: x da esquerda para a direita, y de baixo para cima.

`partes` são os desenhos, cada um com `forma`:
- `elipse` (`centro` [x, y], `raios` [rx, ry]), `caixa` (`caixa` [x0, y0, x1, y1]) e `poligono` (`pontos`, 3 ou mais): o contorno se desenha e a cor enche. `material`: `pedra` (o padrão), `areia`, `agua`, `madeira`, `grama`, `terra`, `telha`, `papel`, `tinta`, `vermelho`, `ouro`, `ferro` ou `vazio` (só o contorno). `rotulo` escreve o nome no meio da forma.
- `linha` (`pontos`, 2 ou mais): o caminho desenhado aos poucos, vermelho por padrão; `ponta` põe a seta no fim, `tracejada` faz o caminho por dentro ou por baixo.
- `anel` (`centro`, `raios`, `n`): as marcas em volta, uma depois da outra (as 80 portas, as colunas, os assentos); `destacar` pinta de vermelho as marcas pelo número (de 1 a n).
- `icone` (`icone`, `pos`, `tam`) e `texto` (`texto`, `pos`, `tam`).

Cada parte entra no `em` dela (sem `em`, uma depois da outra, logo que o painel entra), leva `dur` segundos para se desenhar, sai com `ate` e pode `pulsar` (um destaque vermelho, na palavra). `fluxos` são os pontos que andam pelos caminhos (a gente, a água, a tropa): `pontos` (o caminho) ou `radial` (`centro`, `de` e `para` [rx, ry], `caminhos`: os raios de dentro para fora), `n` pontos por caminho, `dur` (segundos para atravessar), `cor`, `em` e `ate`. Com `uma_vez`, cada ponto passa uma vez e some: o lugar esvazia. Sem, eles andam sem parar.

Monte o esquema como a explicação: cada parte entra na palavra que a nomeia, e o fluxo anda quando a fala diz o movimento. Título, faixa e cartão só dão nome ao que o desenho mostra.

```json
{"tipo": "esquema", "titulo": "COMO O COLISEU ESVAZIAVA", "em": ":primeiro", "ate": "S08:fim",
 "partes": [{"forma": "elipse", "centro": [0.5, 0.5], "raios": [0.46, 0.44], "material": "pedra"},
            {"forma": "elipse", "centro": [0.5, 0.5], "raios": [0.2, 0.17], "material": "areia", "rotulo": "ARENA"},
            {"forma": "anel", "centro": [0.5, 0.5], "raios": [0.46, 0.44], "n": 80, "em": ":oitenta", "destacar": [1, 21, 41, 61]},
            {"forma": "texto", "texto": "76 PORTAS NUMERADAS", "pos": [0.5, 0.06], "em": ":setenta"}],
 "fluxos": [{"radial": {"centro": [0.5, 0.5], "de": [0.22, 0.19], "para": [0.47, 0.45], "caminhos": 20},
             "n": 4, "dur": 2.4, "uma_vez": true, "em": "S08:fluxo"}]}
```

## Ícones disponíveis

Por assunto (os nomes são os do game-icons.net):

- Água e obras: water-drop, waves, water-splash, river, flood, swamp, dam, well, water-fountain, manual-water-pump, water-mill, aqueduct, full-wood-bucket, open-gate e medieval-gate (comportas), stone-bridge, arch-bridge, road.
- Cavar e construir: cave-entrance e mountain-cave (a boca de um túnel), mining, dig-hole, war-pick, miner, mine-wagon, wheelbarrow, ladder, rope-coil, hammer-nails, stone-pile, stone-block, falling-rocks, brick-wall, stone-wall.
- Relevo: mountains, mountaintop, volcano, sea-cliff.
- Campo e comida: wheat, grain-bundle, field, sprout, plow, sickle, farmer, barn, carrot, potato, grapes, bread, meal, wine-glass, fishing-boat.
- Doença e morte: fly (mosquito e febre), medicines, coffin, skull-crossed-bones.
- Poder e gente: crown, laurel-crown, laurels-trophy, throne-king, stone-bust, roman-toga, person, meeple-army, round-table, scales, eagle-emblem.
- Guerra: crossed-swords, roman-shield, centurion-helmet, spartan-helmet, pikeman, cavalry, hill-fort, castle, watchtower, bright-explosion, fire.
- Mar: galley, trireme, galleon, caravel, sinking-ship, pirate-flag, anchor, lighthouse.
- Tempo e lugar: hourglass, sundial, calendar, sun, moon, compass, treasure-map, scroll-unfurled, stone-tablet, quill-ink.
- Outros: ancient-columns, ionic-column, greek-temple, temple-gate, obelisk, coins, coins-pile, elephant, camel, horse-head, huts-village, campfire, prisoner, handcuffed, chart, arrow-down, cross-mark, thumb-up.

### Quando falta um recurso: a internet

- Ícone que não está na lista: procure no game-icons.net (mais de 4.000, no mesmo estilo e na mesma licença CC BY 3.0) com a busca ou lendo o site, e escreva `"autor/nome"` como aparece no endereço do ícone, por exemplo `"icone": "delapouite/dig-hole"` (game-icons.net/1x1/delapouite/dig-hole.html). O painel baixa e guarda na pasta do vídeo; o nome que não existir lá volta como erro.
- Contorno de lago, rio, costa ou região que você precisar desenhar com `area` ou `linha`: busque as coordenadas na internet (Wikipédia, OpenStreetMap, artigos) e use os pontos [longitude, latitude].
- Foto ou pintura entra só no painel `foto` (no máximo 3 por vídeo, com o tratamento do mapa), nunca no lugar do mapa.

## Limites

- Só existe a camada de território `roma_67ac` (Roma em 67 a.C.). Se o vídeo precisar de outro território ou de uma região fora do mapa, pergunte ao Wedson antes (perguntas.json). No visual Atlas, os países e os estados de hoje vão com o `pintar`, sem perguntar.
- Lago, pântano, campo e o contorno de um lugar pequeno (um vale, uma cidade) não são território: desenhe com `area`, no mapa ou numa `lupa`.
- O mapa é o centro do começo ao fim: a foto é um painel de passagem, a luz e o ambiente só mudam o clima em volta dele.
