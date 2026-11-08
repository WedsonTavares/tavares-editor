# 08: Narração e montagem do mapa ilustrado

**O que construir:** você confirma a voz com um clique, a narração é gerada parte por parte no VoiceStudio, você ouve e refaz só a parte errada, confere a prévia rápida, e a montagem final sai em 1080p com NVENC pela fila. O PC não suspende enquanto a montagem roda, e uma montagem interrompida continua de onde parou.

**Bloqueado por:** 07.

**Status:** done

- [x] Antes da narração, a API pede a confirmação da voz, com a voz do canal marcada. Confirmar ou trocar grava a escolha no projeto.
- [x] A narração roda na fila pelo motor (VoiceStudio falso nos testes). Cada parte dá para ouvir pela API, e refazer uma parte gera de novo só ela.
- [x] Com o VoiceStudio fechado, a etapa falha com "Abra o VoiceStudio e espere Motor pronto".
- [x] Prévia rápida (540x960) disponível antes da montagem final.
- [x] Montagem final em 1080x1920 com NVENC em qualidade alta. Se o NVENC falhar, o log avisa que a montagem caiu para a CPU.
- [x] Enquanto um item roda, a anti-suspensão fica ligada (o adaptador falso registra) e desliga quando a fila termina ou pausa.
- [x] Um item de montagem interrompido volta para a fila e, quando roda de novo, reaproveita os quadros já feitos.
- [x] A Fila mostra o progresso do render (quadros feitos e total, tempo que falta).
- [x] A barra superior mostra a situação da placa de vídeo (livre ou em uso pelo painel).

## Comments

- 07/11/2026: conferida pela tela no Linux de ponta a ponta, com o motor de verdade, um VoiceStudio falso que fala (tom) e transcreve, e um `claude` de mentira.
  - Saíram o roteiro, o quadro-chave, a confirmação da voz, a narração de 4 cenas conferida (nota 100 em todas), a prévia e o vídeo final.
  - O vídeo final mediu 1080x1920, 30 qps, 30 s e −14,4 LUFS, com a legenda `.srt` ao lado.
- **Conferência da narração** (pedido do Wedson: "a voz deve sair perfeita"). Cada parte é transcrita e comparada palavra por palavra com a fala e com o texto da legenda, para os números contarem por extenso ou em algarismos. O painel também confere o volume (estourado ou quase mudo) e a duração.
  - A parte que não passa é gerada de novo sozinha, uma vez.
  - Se continuar ruim, a etapa para em "esperando aprovação", com o que a voz leu de diferente, para você ouvir, refazer a parte ou aprovar.
- A montagem roda a prévia rápida e depois o final. A Fila mostra a porcentagem e o tempo que falta, e a barra mostra se a placa está livre ou em uso.
- O PC não suspende enquanto a fila trabalha (`SetThreadExecutionState` no Windows; não faz nada no Linux). Ainda falta conferir isso no pcprincipal (tarefa 19).
- A conferência do vídeo final (volume, quadros pretos, sincronia, NVENC) entra na tarefa 09, junto com a aprovação final.
