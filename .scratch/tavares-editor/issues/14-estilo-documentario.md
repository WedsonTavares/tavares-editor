# 14: Estilo documentário com trava de tipo único

**O que construir:** o estilo 2 de ponta a ponta no formato Longo. O Claude monta o projeto do documentário com imagens do Wikimedia e marca o tipo de cada imagem. A trava impede misturar tipos (o que reprovou o Vídeo 01). O quadro-chave mostra a capa e todas as imagens antes da narração e da montagem.

**Bloqueado por:** 01, 09.

**Status:** ready-for-agent

- [ ] O canal guarda o tipo de imagem escolhido (pintura, gravura ou foto).
- [ ] O Claude gera o projeto do documentário (seções e imagens, com o tipo de cada uma), validado por esquema.
- [ ] Trava: um projeto com imagem de outro tipo é recusado, com a lista das imagens fora do tipo do canal.
- [ ] Quadro-chave: a capa mais uma grade com todas as imagens escolhidas.
- [ ] Narração em partes de até 4.000 caracteres, montagem em 1080p com NVENC, legendas e descrição com capítulos, tudo pelo motor do documentário, na fila.
- [ ] O download do Wikimedia respeita as pausas pedidas pelo servidor (erro 429), como o motor já faz.
