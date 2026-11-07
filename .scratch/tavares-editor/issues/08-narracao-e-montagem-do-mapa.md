# 08: Narração e montagem do mapa ilustrado

**O que construir:** você confirma a voz com um clique, a narração é gerada parte por parte no VoiceStudio, você ouve e refaz só a parte errada, confere a prévia rápida, e a montagem final sai em 1080p com NVENC pela fila. O PC não suspende enquanto a montagem roda, e uma montagem interrompida continua de onde parou.

**Bloqueado por:** 07.

**Status:** ready-for-agent

- [ ] Antes da narração, a API pede a confirmação da voz, com a voz do canal marcada. Confirmar ou trocar grava a escolha no projeto.
- [ ] A narração roda na fila pelo motor (VoiceStudio falso nos testes). Cada parte dá para ouvir pela API, e refazer uma parte gera de novo só ela.
- [ ] Com o VoiceStudio fechado, a etapa falha com "Abra o VoiceStudio e espere Motor pronto".
- [ ] Prévia rápida (540x960) disponível antes da montagem final.
- [ ] Montagem final em 1080x1920 com NVENC em qualidade alta. Se o NVENC falhar, o log avisa que a montagem caiu para a CPU.
- [ ] Enquanto um item roda, a anti-suspensão fica ligada (o adaptador falso registra) e desliga quando a fila termina ou pausa.
- [ ] Um item de montagem interrompido volta para a fila e, quando roda de novo, reaproveita os quadros já feitos.
- [ ] A Fila mostra o progresso do render (quadros feitos e total, tempo que falta).
- [ ] A barra superior mostra a situação da placa de vídeo (livre ou em uso pelo painel).
