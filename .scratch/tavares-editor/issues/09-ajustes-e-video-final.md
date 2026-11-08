# 09: Ajustes e vídeo final

**O que construir:** o vídeo montado toca no Monitor. Você escreve o que quer mudar, o Claude ajusta o projeto e o vídeo é montado de novo, guardando a versão anterior. Quando estiver bom, você dá a aprovação final.

**Bloqueado por:** 08.

**Status:** done

- [x] O player do Monitor toca o MP4 servido pela API, com avançar e voltar (requisições por faixa de bytes).
- [x] A etapa 10 aceita um pedido de ajuste em texto, que põe na fila o Claude editando o projeto e, em seguida, a remontagem.
- [x] A versão anterior do vídeo fica guardada na subpasta de versões.
- [x] Aprovar o vídeo final (aprovação 5) conclui a etapa 10 e libera a 11. Reprovar exige comentário e volta para os ajustes.

## Comments

- 07/11/2026: conferida pela tela no Linux, com o motor de verdade e a conferência de verdade (FFmpeg) até a aprovação final. Tudo bateu (resolução, 30 qps, 30,3 s, −14,4 LUFS, pico −6,5 dBTP, sincronia de 0,08 s, sem quadros pretos), menos a codificação, que caiu para a CPU porque o Linux não tem NVIDIA. No pcprincipal, esse item deve passar.
- **Conferência do vídeo final** (pedido do Wedson: "edição perfeita"), em `servidor/conferencia_video.py`. Mede resolução, quadros por segundo, áudio, duração contra a narração, volume (−14 ± 1,5 LUFS), pico verdadeiro (até −1 dBTP), sincronia (diferença de até 0,25 s), trechos pretos e se a montagem caiu para a CPU. O relatório aparece ao lado do player, e o que não passou vai na mensagem da etapa.
- **Pedido de ajuste**: "Pedir ajuste" já põe o ajuste na fila. O Claude mexe no projeto, o painel narra de novo só as cenas cuja fala mudou (com a mesma conferência da voz), remonta e confere de novo. O vídeo e as partes anteriores ficam em `versoes/`.
- O player avança e volta (faixas de bytes, 206).
