# 103: a mídia comum do perfil (a marca do canal, os sons e os emojis)

**O que construir:** o que se usa em todo vídeo do perfil fica uma vez só, em `<pasta do estúdio do perfil>/04_midia_comum/`, como a pasta da Edilaine já organiza:
- `marca_do_canal/`: a vinheta de entrada, o pedido de like, o coração e o "Obrigada por assistir";
- `efeitos_sonoros/`: os sons de Zelda, o whoosh, o pop e o ding;
- `emojis/`;
- `musicas/`.

O roteiro de edição usa esses arquivos pelo caminho `comum/…` (por exemplo `comum/efeitos_sonoros/zelda-navi-listen.mp3`).

Pedido do Wedson (14/11): "pode movê-los sim para mídia comum, para ficar organizado o padrão do sistema"; "pode apagar os 15 GB temporários, que fica para o fim".

**Bloqueado por:** nada.

**Status:** done (14/11)

- [x] A 6M do vídeo de material grava em `material/midia-comum.json` onde fica a mídia comum do perfil (só se a pasta existir) e mede os arquivos dela, sem transcrever.
- [x] O roteiro de edição aceita `comum/…`. O arquivo tem de existir na mídia comum; o motor acha o arquivo lá.
- [x] O pedido da decupagem lista a mídia comum, com a duração de cada arquivo.
- [x] O perfil sem `04_midia_comum/` continua como hoje.
- [x] **A pasta da Edilaine:** (os temporários: ver o HANDOFF)
  - a marca do canal e os sons de Zelda saem de `teste de edição/` e vão para `04_midia_comum/`;
  - o material do vídeo do Hookshot vai para a pasta do vídeo dele;
  - no fim, os temporários são apagados (`_trabalho_claude`, `_analise_claude` e a cópia de uma gravação que já está em `Vídeos`), com a lista conferida antes.

**Como ficou (14/11):** a 6M do Material dinâmico anota a mídia comum em `material/midia-comum.json`. O roteiro e o motor acham `comum/…` por `material.arquivo_do_material`, e a decupagem recebe a lista com a duração. Na pasta da Edilaine:
- a marca do canal e os sons de Zelda foram para `04_midia_comum/`;
- o pedido de like da Navi (o modelo B aprovado) foi refeito com fundo transparente, em pé e deitado (`marca_do_canal/like_navi_*.mov`, gerador em `02_ferramentas/gerar_like_navi.py`);
- o material do vídeo do Hookshot foi para `03_material_bruto/` dele.
