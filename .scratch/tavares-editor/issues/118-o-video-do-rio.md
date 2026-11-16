# 118: o que o vídeo 10 (Rio Amazonas) mostrou

**O que construir:** corrigir, no Atlas novo, o que o Wedson viu no vídeo 10 (16/11) e o que a análise quadro a quadro achou por trás.

Pedido do Wedson (16/11): "no minuto 1:13 as falas se misturaram [...] repete a palavra caídas [...] quando não a gente, ele mostra uma casa. O aviãozinho está correndo de ré [...] vários X [...] só com a marcação branca [...] ele está fazendo um quadradinho com as ilustrações [...] estranha [...] mas antes de tudo [...] olha o vídeo a fundo e compare por que está dando esses problemas."

O que a análise achou:
- 1:13: o reconhecedor de fala (o Whisper com o texto de dica) resumiu "quilômetro quadrado" como "km²" e marcou o fim da fala 0,38 s antes do real; a cena seguinte entrou em cima. Em quase toda cena o fim marcado vinha 0,1 a 0,4 s antes do real, e o respiro de 0,35 s da 117a virava quase nada.
- 0:37 ("caídas"): a voz diz uma vez; a palavra aparecia ao mesmo tempo na legenda e no rótulo do quadro "A margem do rio".
- A casa: na fala "quase não há gente", o desenho de uma casa sozinha.
- O avião de ré: o pedido dizia "facing right", o FLUX desenhou olhando para a esquerda, e nada conferia.
- Os X: o Claude pintou os 5 de branco ("cor": "#ffffff"), o mesmo erro das espadas do Chile.
- Os quadradinhos: "A cheia em Manaus" (corte), "A largura do rio" e "O rio que ela cruza" (lupa) e "A margem do rio" (esquema), os quadros de cartão do Atlas antigo.

**Status:** feito no código (na cópia de trabalho); o vídeo 10 é refeito com o pedido de ajuste.

- [x] **118a. O fim real da voz:** no Atlas novo, o começo e o fim de cada fala vêm do som do WAV (o primeiro e o último trecho de 10 ms acima de 35 dB abaixo do pico), no motor e na conferência. No vídeo 10, o respiro da S20 para a S21 vai de 0 a 0,42 s, e o vídeo, de 86,9 para 93,9 s (dentro dos 92 a 106 s do Isso Virou História).
- [x] **118b. Sem os quadros de cartão:** a trava recusa o esquema, o corte, a lupa, o cartão, o gráfico e as barras no Atlas novo, e o pedido manda explicar no mapa e no desenho de época.
- [x] **118c. O X vermelho:** no Atlas novo, o X sai sempre vermelho.
- [x] **118d. O desenho que anda olha para onde vai:** o painel pede de lado, olhando para a direita; o motor vira para o lado do movimento; "virar" inverte; a revisão confere.
- [x] **118e. O que a fala nega não aparece** (o pedido do quadro-chave).
- [x] **118g. As skills no molde:** o Lupa no Mapa na versão 5 e o Roma em Mapas na versão 6 (pedido do Wedson, 16/11).
- [x] **118h. O globo não quebra:** a medida da voz devolvia o número do numpy, que chegava ao filtro do globo do PIL e derrubava a montagem do vídeo 10; agora devolve número do Python (o teste confere o tipo).
- [x] **118i. O corte da narração no silêncio de verdade** (0:42, "cortou o fim da caídas e sobrou na S10"): o corte entre as cenas do bloco narrado ia para o ponto mais quieto entre as marcações do reconhecedor, que caíam dentro de "caídas"; agora vai para o meio do primeiro silêncio de verdade depois da palavra (60 ms abaixo de 40 dB do pico). No vídeo 10, o "das" voltou do começo da S10 para o fim da S09 (os áudios originais estão em versoes).
- [ ] **118f.** A suíte, o commit e o push; o vídeo 10 refeito.

A régua do Isso Virou História (os 7 Shorts medidos quadro a quadro) também mostrou, no vídeo 10: a música 33 dB abaixo da voz (a deles, ~13) e subindo 17 dB nas pausas (a deles, ~3); 27 efeitos sonoros fortes (os deles, ~8); 35 entradas por minuto em 0,22 s (as deles, 16 em 0,38 s); a viagem da câmera em 0,32 s (a deles, 0,76 s). Isso muda o som e o ritmo de todos os vídeos do Atlas e espera a decisão do Wedson.
