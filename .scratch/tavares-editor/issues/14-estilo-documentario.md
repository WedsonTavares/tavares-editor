# 14: Estilo documentário com trava de tipo único

**O que construir:** o estilo 2 de ponta a ponta no formato Longo. O Claude monta o projeto do documentário com imagens do Wikimedia e marca o tipo de cada imagem. A trava impede misturar tipos (o que reprovou o Vídeo 01). O quadro-chave mostra a capa e todas as imagens antes da narração e da montagem.

**Bloqueado por:** 01, 09.

**Status:** done (08/11)

- [x] O canal guarda o tipo de imagem escolhido (pintura, gravura ou foto).
- [x] O Claude gera o projeto do documentário (seções e imagens, com o tipo de cada uma), validado por esquema.
- [x] Trava: um projeto com imagem de outro tipo é recusado, com a lista das imagens fora do tipo do canal.
- [x] Quadro-chave: a capa mais uma grade com todas as imagens escolhidas.
- [x] Narração em partes de até 4.000 caracteres, montagem em 1080p com NVENC, legendas e descrição com capítulos, tudo pelo motor do documentário, na fila.
- [x] O download do Wikimedia respeita as pausas pedidas pelo servidor (erro 429), como o motor já faz.

**Como ficou:** o canal guarda `tipo_imagem` (pedido ao criar um canal documentário; dá para mudar no Inspetor do canal). No quadro-chave, o Claude escreve o projeto com as seções, a narração em `narracao/*.txt` e `tipos_das_imagens`; `servidor/projeto_documentario.py` confere o esquema, a narração de até 4.000 caracteres por seção e a trava do tipo único (lista as imagens fora do tipo), e completa formato, voz e nome do MP4. O motor `--quadro-chave` baixa as imagens e desenha a capa e a grade; imagem que não baixou vira aviso na aprovação. Narração (`--narracao`), montagem (completa: 1080p com NVENC, legendas, `descricao_final.txt` com capítulos e a timeline) e ajustes (narra de novo só a seção cuja fala ou voz mudou) rodam pelo motor do documentário, na fila. O pacote usa os capítulos que o motor mediu. Conferido com o motor de verdade em modo de teste num projeto do jeito que o painel monta. O download do Wikimedia com as pausas do 429 já é do motor.

**Revisão em dois eixos, corrigida:** a narração do documentário passa pela mesma conferência do mapa (cada seção como uma cena: transcrição, volume, duração, refaz uma vez e "ouça esta parte"), e o áudio velho é achado do mesmo jeito; a voz do motor do documentário foi para -15 LUFS (como o mapa), para o vídeo final ficar nos -14 do YouTube que a conferência pede; a queda para a CPU do documentário ("processador (libx264)") agora aparece na conferência; a capa que não baixou entra no aviso do quadro-chave; legenda que não saiu vira aviso no log; a versão com legenda na tela vai para versoes/ junto; o ajuste confere o tipo com que o vídeo foi feito (guardado no projeto); a rota do tipo só vale no documentário e atualiza o canal.json; a aba Narração mostra as seções.
