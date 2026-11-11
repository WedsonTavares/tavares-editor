# 64: os arquivos mortos da montagem

**O que construir:** pedido do Wedson em 11/11: "o que acontece ao gerar um vídeo novo? Tem duplicação no vídeo final? Nas pastas do Roma parece que gera dois vídeos. A gente precisa otimizar para não ficar pegando espaço com arquivos mortos."

O vídeo 03 do Roma em Mapas ocupava 672 MB, e só 144 MB eram o vídeo final. O resto:

- os quadros da prévia em `_render/quadros_540x960_15` (185 MB): o motor apaga os quadros do final, mas não os da prévia;
- o áudio montado `_render/audio_final.wav` (21 MB);
- a prévia `_previa.mp4` (8 MB), que a tela só mostra enquanto o final não existe;
- duas cópias inteiras do vídeo em versoes/ (144 MB cada), uma a cada ajuste.

No documentário, ficam o vídeo sem áudio (1,3 GB no vídeo 01 da Bíblia) e a narração colada em `_montagem/audio`; o motor refaz os dois a cada montagem.

**Decisões do Wedson (11/11):** em versoes/, fica só a cópia do último vídeo guardado (para comparar com o novo). A limpeza do que já existia foi aprovada.

**Status:** done (11/11)

- [x] `servidor/sobras.py`: `depois_do_final` apaga a prévia, `_render`, `_montagem/audio`, `_montagem/video_sem_audio_*.mp4` e, em versoes/, as prévias e os vídeos das versões mais velhas que a última com vídeo (a pasta que só tem prévia não conta). Ficam o final, o `_legendado`, a narração, as fotos, os projetos, os clipes e as imagens do documentário e os trechos do meu material (o ajuste e a versão de gancho aproveitam). O que o Windows não deixa apagar (a prévia aberta no navegador) fica para a próxima, sem erro (`tests/servidor/test_sobras.py`).
- [x] As três montagens (mapa, meu material e documentário) chamam a limpeza depois do vídeo final, e o log diz quanto saiu.
- [x] Limpeza única do estúdio, com a lista conferida antes: 4,5 GB (o vídeo do Lupa que estava rodando ficou de fora).
