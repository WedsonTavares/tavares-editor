# 113: o material numa pasta só

**O que construir:** na aba Material, o botão "Escolher a pasta do material". Você escolhe uma pasta, de qualquer lugar do PC, e o painel põe cada arquivo no seu campo.

Pedido do Wedson (14/11): "eu só quero selecionar a pasta ali no painel, não quero ficar colocando coisinha por coisinha"; "veja o padrão da pasta como ela é criada".

**Status:** done (14/11)

- [x] **As subpastas do padrão da Edilaine dizem o campo de cada arquivo:**
  - `video_jogo` vai para as gravações, sem fala: a 6M mede, faz as folhas e não transcreve o som do jogo;
  - `video_apresentadora` vai para as gravações;
  - `audio_voz` vai para os áudios;
  - `fotos_e_prints` vai para as fotos;
  - `musica` vai para as músicas;
  - `efeitos_sonoros` e `legendas_srt` vão para outros.
- [x] **Fora dessas subpastas, vale a extensão.** O que não é vídeo, áudio, foto nem legenda fica de fora, e a tela diz o quê.
- [x] **Nada é copiado nem sobrescrito:** o arquivo vem por link no mesmo disco (por cópia em outro disco), e o nome que já está no campo fica como está.
- [x] **Só a pasta escolhida na janela do painel** (os outros pedidos são recusados), e a 6M entra na fila sozinha.
- [x] **O jeito de antes continua:** os campos de arrastar e a pasta pelo Explorer.
