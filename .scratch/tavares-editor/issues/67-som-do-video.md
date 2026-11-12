# 67: o som do vídeo (música e efeitos)

**O que construir:** pedido do Wedson em 11/11: "a gente não tá cuidando muito bem do áudio... música de fundo, efeito de transição, efeitos certos, que vão dar mais vida ao vídeo. Estão bem repetitivos. E veja que tipo de áudio o pessoal desse nicho mais usa."

O que foi medido:

- **Vídeo 01 do Lupa no Mapa (Karl):** 118 efeitos em 81 s (61 whoosh e 39 pop sempre iguais, 11 impactos). O mesmo som se repetiu em menos de 1 s 40 vezes, e 33 vezes dois efeitos caíram colados (aos 16,2 s, cinco whooshes juntos, que somam e estouram). Nenhuma música: as pastas `musica` dos dois canais só têm o LEIA.txt. Metade das pausas da fala cai no silêncio (fundo a −46,6 dB).
- **Quatro Shorts do GeoGlobeTales:** trilha do começo ao fim, sem silêncio nas pausas (89 a 100% das pausas com som, fundo de −22 a −26 dB), suave e sem batida marcada (o andamento não aparece firme em nenhum), entre −14,6 e −18 LUFS. As descrições não creditam a música. Os efeitos não dá para separar por medição.

As fontes conferidas em 11/11:

- **Música:** a Biblioteca de Áudio do YouTube, a única que o YouTube garante que não gera Content ID e que pode monetizar (o filtro "Atribuição não necessária"). Ela é baixada no YouTube Studio, com o login do Wedson. A música do Pixabay tem relatos de reclamação de direitos (autores registram as faixas).
- **Efeitos:** o Kenney (CC0, domínio público; "Interface Sounds" tem 100 sons), os pacotes Sonniss GameAudioGDC (grátis, sem crédito, "YouTube videos you monetize"; arquivos grandes) e o Mixkit (licença grátis sem crédito, pelas fontes secundárias; conferir o texto antes de usar).

**Status:** partes 1 e 2 feitas (11/11)

O que o GeoGlobeTales usa, medido no Short do Karl (a voz separada pelo Demucs do VoiceStudio; os trechos extraídos foram apagados depois, a pedido do Wedson, e nada deles entra no canal): 118 efeitos em 103 s, 69% cliques curtos (cada ícone, rótulo ou foto que entra; o texto palavra por palavra; o contador), 15% whoosh (só a viagem da câmera e a troca de quadro), 3 booms (o perigo que acende), 2 risers (o mergulho na selva) e 2 dings. No Short do Darién: 59 por minuto, 61% cliques e 31% whoosh.

- [x] A música abaixa quando a voz fala e volta nas pausas (`sidechaincompress` pela voz já normalizada), e entra em 1 s. Vale em todo canal com música; hoje nenhum tem.
- [x] O painel leva a cada vídeo a faixa seguinte do canal, pela ordem (antes, sempre a primeira). O LEIA.txt dos canais novos diz para pôr de 6 a 10 faixas.
- [x] No Atlas, os efeitos colados (menos de 0,12 s) viram um só, o mais forte; o mesmo som não repete em menos de 0,3 s; e cada repetição sai num tom um pouco diferente (seis tons, de 0,91 a 1,06). O Roma em Mapas não muda.
- [ ] O Wedson baixa de 6 a 10 faixas por canal na Biblioteca de Áudio (Cinematográfico ou Ambiente, clima de curiosidade ou suspense leve, sem bateria forte) e põe na pasta `musica` do canal.
- [x] Os sons novos do Atlas (parte 2): uma pasta de amostras na Área de Trabalho, que o Wedson ouviu e aprovou ("aprovo todos que eu deixei lá; deve ser usado com cuidado, na hora certa, no local certo e no jeito certo"): 5 cliques e 5 dings do Kenney (CC0), 5 whooshes, 3 risers e 3 booms gerados por código; nenhum tique ficou. Em `assets/sfx/atlas/<tipo>/`, com o mesmo volume dentro de cada tipo e a `LICENCA.txt`. O motor escolhe sozinho (`sons_do_atlas`): o clique no que aparece (o rótulo, que era mudo, também), o ding em até dois alfinetes com bandeira, o boom no brilho vermelho e no impacto (um a cada 6 s), o whoosh do tamanho da viagem da câmera, passando para o lado em que ela vai, e no globo, no cartão 3D, no painel que entra e no país que muda de lugar, o riser no mergulho (acabando na chegada) e nada na linha que se desenha. No projeto do Karl: 78 efeitos em 81 s (60% cliques, 28% whoosh, 16 arquivos diferentes); os efeitos sozinhos a −28,1 LUFS (antes −27,4) e o pico de −4,6 para −12,9 dBFS.
- [ ] O clima de fundo da neve e da selva (vento, floresta), bem baixo.
- [x] Em todos (12/11, pedido do Wedson: "esses efeitos de som... se não tiver nos outros, adicione; com cuidado"): os sons do Atlas valem também no satélite e no pergaminho (o Roma em Mapas); o painel de pergaminho entra com whoosh, a frota que se move também, e o ajuste sutil de enquadramento (a câmera anda menos de 60 px e o zoom muda menos de 25%) fica em silêncio, porque no Roma quase toda cena muda um pouco o zoom. No documentário, a música passa a abaixar sob a voz e o botão de curtir entra com um dos cliques aprovados. O meu material já abaixava a música; efeitos nele vêm com o estilo do GTA. No Roma 17: 25 efeitos em 36 s, e os títulos, que tocavam o impacto 8 vezes, dão o clique.

Testes: `tests/motores/test_motor_som_do_atlas.py` e `tests/servidor/test_musica_do_canal.py`.
