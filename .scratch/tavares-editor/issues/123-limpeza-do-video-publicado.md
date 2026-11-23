# 123: a limpeza do vídeo publicado

**O que construir:** quando o vídeo está publicado de verdade, os arquivos dele vão para a Lixeira, inclusive o vídeo final; ficam só os textos que a aba Métricas e o Placar continuam lendo.

Pedido do Wedson (22/11): "tem como remover esses vídeos assim que for aprovado e concluído o vídeo? [...] quando concluir não tem porque manter no PC"; e, depois: "quando eu preencher métricas com o link do vídeo postado pode apagar, inclusive o vídeo feito, apague tudo [...] garantido que foi publicado aí sim pode fazer a limpeza". Nas escolhas: "Só os textos das métricas" e "Mandar para a Lixeira".

**Status:** feito

## Por quê

Medido nos vídeos 16, 17 e 20 do Lupa no Mapa: o vídeo final tem de 320 a 420 MB e os vídeos guardados em `versoes/` de 0 a 660 MB; o resto (narração, quadros, figurinhas, música, capas, o original) soma uns 30 MB. Publicado o vídeo, nada disso é usado.

## Como funciona

- **Quando:** o YouTube confirma o link que você guardou na aba Métricas: ao guardar o link (com a chave do YouTube no perfil; a conferência não vira leitura) ou na primeira leitura dos números que der certo. O link que o YouTube não acha não apaga nada. Uma vez por vídeo (`limpo_em` em publicacao.json).
- **O que fica:** video.json, CONTEXTO.md, conversa.json, publicacao.json, metricas.json, pacote.json, roteiro.md, uso-da-ia.json, skill-proposta.md e logs/ (menos de 1 MB): a aba Métricas segue lendo as views, o Placar segue comparando, e a validação da etapa 12 segue funcionando.
- **O resto:** vai para a Lixeira do Windows, cada item com o nome dele (dá para recuperar; o espaço volta ao esvaziar a Lixeira).
- **De fora:** o vídeo "com o meu material" (a pasta guarda as gravações) e o take do vídeo longo.
- A aba Métricas avisa, embaixo do link.

## Tarefas

- [x] **123a.** `limpeza_do_publicado.depois_de_publicar` e `vale_para`.
- [x] **123b.** A Lixeira com vários itens de uma vez (`mandar_varios_para_lixeira`), conferida no Windows de verdade.
- [x] **123c.** Ao guardar o link (com a chave) e na leitura dos números.
- [x] **123d.** O aviso na aba Métricas; a suíte, o commit e o push.
