# 84: a busca do dia

**O que construir:** pedido do Wedson em 13/11.

> "Eu faço a busca de canal e trago vários vídeos, os dos canais aquecidos no momento. Se eu trouxer 20, o vigésimo sai 20 dias depois da postagem, e pode estar desatualizado. Na frente do nome do canal, quero um botão de pesquisa: ele vai ao YouTube e traz os vídeos mais quentes, os nichos e as hashtags mais altas do momento (naquele dia, ou até 2 dias antes), numa pesquisa minuciosa, aprofundada e verificada, que faça sentido com o nicho do canal. É só um botãozinho: busca do dia. Sem mexer no que já está feito."

Depois:

> "A partir do vídeo criado, segue a mesma organização dos outros, no mesmo local. A busca deve ser perfeita: os vídeos mais top do momento, e eu escolho um ou dois para publicar no mesmo dia ou depois. Confira se não é o mesmo vídeo das pautas que já estão aí (tenho 15 no Lupa no Mapa que ainda não comecei)."

Combinado: 3 pautas por busca, com uma janela de 48 horas.

**Status:** done (13/11)

## Como é hoje

O lote de 15 pautas (etapa 5) olha três coisas:
- os últimos vídeos do canal modelo;
- os Shorts do nicho "desta semana", pela busca da página do YouTube;
- o que pegou no nosso canal.

Feito o lote, as pautas esperam a vez, e quem faz um vídeo por dia chega à última duas semanas depois.

**Conferido em 13/11:** pela página do YouTube (yt-dlp), os filtros de data quase não trazem nada.
- "Hoje": 5 vídeos.
- "Esta semana": 1.
- "Shorts desta semana" da etapa 5: 0.

Sem filtro, a mesma busca traz 20 vídeos. A busca do dia usa, por isso, a YouTube Data API, que filtra pela data de postagem de verdade.

## O que construir

- [x] **Botão "Busca do dia"** ao lado do nome do canal, na página do canal. Só roda no clique, uma busca por vez, ao lado da fila (como a pesquisa de nichos). O andamento aparece embaixo do nome.
- [x] **Coleta** pela API, com a chave do perfil (sem chave, a busca recusa e explica):
  - os envios recentes do canal modelo, com data e views;
  - as tags que o canal modelo mais usa viram os termos em inglês;
  - o nome do nicho e as buscas que o autocompletar sugere para ele viram os termos em português;
  - a busca da API pelos mais vistos postados nas últimas 48 horas, em cada termo (só Shorts no canal vertical);
  - a leitura dos vídeos achados (data, views, curtidas, comentários, tags e hashtags). A velocidade é medida em views por hora desde a postagem;
  - o ranking dos mais quentes, as hashtags que mais aparecem (pesadas pelas views) e o que o modelo postou nas 48 horas;
  - tudo fica gravado em `busca-do-dia/<data>/coleta.json` e `coleta.md`, na pasta do canal.
- [x] **Análise do Claude** (esforço máximo, pelo rodízio de contas). Ele lê a skill do canal, o micropúblico e o CONTEXTO.md:
  - cruza o que está quente com o nicho e as regras da Fábrica;
  - pesquisa cada assunto na internet (os fatos e a data, com 2 fontes ou mais);
  - não repete nada do que o canal já tem: pautas esperando, aprovadas, feitas, descartadas e vídeos;
  - entrega até 3 pautas em `pautas-do-dia.json`, cada uma com título, tema, o vídeo quente que a inspirou e os números, por que agora, até quando vale, os fatos com as fontes e o que falta conferir;
  - passa os títulos pelo humanizer.
- [x] **O painel confere antes de juntar:**
  - fica de fora a pauta sem fonte e a que repete um título ou tema que o canal já tem (a última trava, depois da conferência do Claude);
  - as que passam entram em "Pautas para aprovar", com o selo "do dia" e até quando valem;
  - as pautas que já esperavam aprovação ficam: a busca só acrescenta.
- [x] **Depois**, o fluxo é o de sempre: aprovar, "Criar e começar" e o vídeo na lista do canal. O `pauta.md` do vídeo leva os fatos, as fontes e o por que agora.
- [x] **O custo** fica anotado no `uso-da-ia.json` da pasta do canal, como "busca do dia".
- [x] **O que não muda:** a etapa 5, o lote de 15, as pautas guardadas, a fila e o fluxo do vídeo. O Atualizar não reinicia o painel com a busca rodando.

**Conferido com a coleta de verdade do Lupa no Mapa (13/11, sem o Claude):**
- vieram 227 vídeos das últimas 48 horas, com o do GeoGlobeTales de 19 horas atrás entre eles;
- a primeira versão misturava títulos em russo e híndi, e as hashtags genéricas (#shorts) ficavam no topo;
- as buscas em português trouxeram 98 vídeos, e nenhum chegava ao top 40 pela velocidade, porque o Brasil tem números menores que o mundo.

O que mudou depois disso:
- o título em outra escrita e as hashtags genéricas ficam de fora;
- o pedido traz duas listas, "lá fora" (inglês e canal modelo, 30 vídeos) e "no Brasil" (português, 15 vídeos), cada uma com o seu ranking.

**Cota do YouTube:** cada busca da API custa 100 unidades. Com 3 termos em português e 3 em inglês, mais as leituras, a busca gasta umas 610 das 10 mil unidades do dia.
