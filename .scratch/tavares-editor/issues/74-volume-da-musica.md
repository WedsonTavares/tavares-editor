# 74: a música no mesmo nível, bem abaixo da voz

**O que construir:** pedido do Wedson em 12/11, ao pôr a primeira música no Lupa no Mapa: "como vai ficar os cortes dessa música [...] tem que tomar muito cuidado para essa música não roubar a narração e os efeitos". E: "muito cuidado também que as plataformas como YouTube, TikTok, Instagram [...] às vezes o som fica mais alto do que no editor, fica mais baixo".

O volume da música no motor do mapa era fixo (`volume_musica` 0,09, isto é, 9% da faixa). O resultado dependia de quão alta a faixa veio gravada: no teste, uma faixa alta e uma baixa saíam com 29,5 dB de diferença.

**Status:** done (12/11)

- [x] **O motor mede a faixa.** Ele mede o trecho que entra no vídeo (EBU R128) e põe a música em −30 LUFS antes de ela abaixar sob a voz (`volume_da_musica`, `ALVO_DA_MUSICA`).
  - **Como o alvo foi escolhido.** Simulei com a voz do El Niño (−15 LUFS): a voz tira uns 11 dB da música quando fala.

    | Música antes de abaixar | Distância da voz |
    |---|---|
    | −24 LUFS | 20 dB |
    | −27 LUFS | 23 dB |
    | **−30 LUFS** | **26 dB** |
    | −33 LUFS | 29 dB |

    Os Shorts do GeoGlobeTales ficam uns 25 dB abaixo da voz; −30 deixa um pouco de folga.
  - Ele nunca sobe a faixa acima do volume original.
  - Se a medição falhar, fica o 0,09 de antes. `volume_musica` no projeto continua mandando.
- [x] **O resto continua igual:**
  - a música começa do início da faixa, com fade de 1 s;
  - ela corta no fim do vídeo, com fade de 1,5 s;
  - se a faixa for curta, ela repete;
  - ela abaixa quando a voz fala (tarefa 67).
- [x] **O que não muda:** o documentário (motor dele, `volume_musica` 0,12) e os vídeos já feitos (as pastas de música do Roma e do Lupa estavam vazias).

**A faixa do Wedson** ("cinemact-hereic-epic.mp3", 2 min 46 s):
- Ela veio gravada alta: −8,9 LUFS, e −9,3 nos primeiros 82 s.
- Na prévia com o El Niño antigo, o vídeo ficou em −15,0 LUFS, com pico de −1,8 dBTP, e a música, depois de abaixar, em −41,8 LUFS: 27 dB abaixo da voz.
- O arquivo tem a marca "dash", de áudio convertido de vídeo de streaming. Falta confirmar a origem antes de publicar com ela, por causa de reclamação de direitos.

**As plataformas:**
- O YouTube abaixa o que passa de −14 LUFS e não sobe o que fica abaixo. TikTok e Instagram ficam perto de −14, mas por fontes não oficiais.
- O vídeo sai em −15 LUFS e com pico abaixo de −1 dBTP. Assim, a plataforma não o abaixa, e a recompressão não estoura o som.
- A normalização das plataformas é um ganho só, no vídeo inteiro, então a proporção entre voz e música não muda.

Testes: `tests/motores/test_motor_som_do_atlas.py` (a faixa alta e a baixa no mesmo nível, bem abaixo da voz).
