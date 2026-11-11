# 67: o som do vídeo (música e efeitos)

**O que construir:** pedido do Wedson em 11/11: "a gente não tá cuidando muito bem do áudio... música de fundo, efeito de transição, efeitos certos, que vão dar mais vida ao vídeo. Estão bem repetitivos. E veja que tipo de áudio o pessoal desse nicho mais usa."

O que foi medido:

- **Vídeo 01 do Lupa no Mapa (Karl):** 118 efeitos em 81 s (61 whoosh e 39 pop sempre iguais, 11 impactos). O mesmo som se repetiu em menos de 1 s 40 vezes, e 33 vezes dois efeitos caíram colados (aos 16,2 s, cinco whooshes juntos, que somam e estouram). Nenhuma música: as pastas `musica` dos dois canais só têm o LEIA.txt. Metade das pausas da fala cai no silêncio (fundo a −46,6 dB).
- **Quatro Shorts do GeoGlobeTales:** trilha do começo ao fim, sem silêncio nas pausas (89 a 100% das pausas com som, fundo de −22 a −26 dB), suave e sem batida marcada (o andamento não aparece firme em nenhum), entre −14,6 e −18 LUFS. As descrições não creditam a música. Os efeitos não dá para separar por medição.

As fontes conferidas em 11/11:

- **Música:** a Biblioteca de Áudio do YouTube, a única que o YouTube garante que não gera Content ID e que pode monetizar (o filtro "Atribuição não necessária"). Ela é baixada no YouTube Studio, com o login do Wedson. A música do Pixabay tem relatos de reclamação de direitos (autores registram as faixas).
- **Efeitos:** o Kenney (CC0, domínio público; "Interface Sounds" tem 100 sons), os pacotes Sonniss GameAudioGDC (grátis, sem crédito, "YouTube videos you monetize"; arquivos grandes) e o Mixkit (licença grátis sem crédito, pelas fontes secundárias; conferir o texto antes de usar).

**Status:** parte 1 feita (11/11)

- [x] A música abaixa quando a voz fala e volta nas pausas (`sidechaincompress` pela voz já normalizada), e entra em 1 s. Vale em todo canal com música; hoje nenhum tem.
- [x] O painel leva a cada vídeo a faixa seguinte do canal, pela ordem (antes, sempre a primeira). O LEIA.txt dos canais novos diz para pôr de 6 a 10 faixas.
- [x] No Atlas, os efeitos colados (menos de 0,12 s) viram um só, o mais forte; o mesmo som não repete em menos de 0,3 s; e cada repetição sai num tom um pouco diferente (seis tons, de 0,91 a 1,06). O Roma em Mapas não muda.
- [ ] O Wedson baixa de 6 a 10 faixas por canal na Biblioteca de Áudio (Cinematográfico ou Ambiente, clima de curiosidade ou suspense leve, sem bateria forte) e põe na pasta `musica` do canal.
- [ ] Sons novos para os momentos do Atlas (o globo, o ano, o alfinete, o país pintado, a foto) e o clima de fundo da neve e da selva, de fontes livres, com uma pasta de amostras que o Wedson ouve e aprova antes.
- [ ] Decidir se a limpeza e a variação dos efeitos valem também para o Roma em Mapas.

Testes: `tests/motores/test_motor_som_do_atlas.py` e `tests/servidor/test_musica_do_canal.py`.
