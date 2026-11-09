# 25: Banco de assets do perfil

**O que construir:** Imagens, ícones, trechos e músicas usados num vídeo vão para um banco do perfil, compartilhado entre os canais, com etiquetas, origem e licença classificadas pelo Claude. Antes de baixar ou gerar, os pedidos procuram no banco. Decisão Q42 ("com opção de reaproveitamento futuro").

**Bloqueado por:** 09.

**Status:** ready-for-human (feita no Linux em 08/11; falta conferir no pcprincipal, na lista da tarefa 19)

- [x] Concluir a montagem registra no banco os assets usados, com tipo, etiquetas, origem e licença, e liga cada um ao vídeo.
- [x] Buscar no banco por etiqueta ou tema pela API.
- [x] Os pedidos das etapas recebem o índice do banco e preferem reaproveitar.
- [x] Os créditos do pacote de publicação incluem a licença dos assets reaproveitados.
- [x] Tela: aba "Banco" com miniaturas, filtros e etiquetas.

## Comments

- 08/11/2026, feita no Linux:
  - o banco fica na pasta do estúdio do perfil, em "Banco de assets/" (os arquivos por tipo e `indice.json`), compartilhado entre os canais (`servidor/banco_de_assets.py`). O mesmo arquivo entra uma vez só (pelo conteúdo) e fica ligado a cada vídeo que o usou;
  - quando a montagem termina, entram as imagens do documentário, com a licença, o autor e a página que o Wikimedia informa (o `creditos.json` do motor), e as fotos e músicas do meu material, com licença própria. A gravação e a fala são do vídeo e não entram; o mapa usa os ícones do painel;
  - as etiquetas começam pelo que o painel sabe (o tipo de imagem do canal, a seção, o motivo do trecho, o nome) e o Claude do pacote completa, na mesma rodada, sem pedido a mais (`banco-etiquetas.json`);
  - o pedido do quadro-chave do documentário recebe as imagens do banco do tipo do canal; a que o Claude escolher vem para `imagens/` com o crédito em `creditos.json`, e o motor não baixa de novo. Assim o crédito e a licença saem na descrição do vídeo (os créditos do pacote);
  - a busca vai pela API (`GET /api/perfis/{id}/banco?busca=&tipo=`), por etiqueta, tema, nome, origem ou licença, sem acento; a janela "Banco de assets" abre pelo ícone de imagens no Estúdio, com busca, filtro por tipo, miniaturas, etiquetas, licença e os vídeos que usaram;
  - o nome das imagens no painel é o mesmo do motor (`projeto_documentario.arquivo_da_imagem`, conferido por teste contra o `slug` do motor);
  - conferido pela tela com o motor de verdade: a foto do material entra no banco depois da montagem.
- 08/11/2026, depois da revisão:
  - a trava do tipo único usa um campo próprio (`tipo_imagem`, vindo de `tipos_das_imagens` do projeto), nunca etiqueta: uma gravura etiquetada "pintura" não entra num canal de pintura;
  - o Claude do pacote etiqueta só os assets do vídeo dele; você corrige pela janela (o lápis em cada item, `PUT /api/perfis/{id}/banco/{asset}/etiquetas`), e a correção troca as etiquetas;
  - índice ilegível nunca é regravado: nada é gravado e a janela avisa. A gravação tem trava entre painéis, arquivo temporário único e nova tentativa no Windows;
  - imagem que sumiu da pasta do banco é baixada de novo, sem derrubar o quadro-chave;
  - o ajuste do documentário também recebe o banco e traz a escolhida; o ajuste aprovado registra o que mudou; a música do canal usada no vídeo entra no banco ("licença a conferir");
  - a busca acha também pelo canal que usou e pelos outros nomes do mesmo arquivo.
- Fica de fora por ora: o meu material reaproveitar do banco (as fotos e músicas são suas; a decupagem usa o que está em `material/`).
