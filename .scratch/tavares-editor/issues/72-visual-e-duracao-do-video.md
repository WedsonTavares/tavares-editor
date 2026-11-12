# 72: o visual e a duração escolhidos para um vídeo só

**O que construir:** pedido do Wedson em 12/11: "tem como usar aquela troca só para um vídeo específico? Antes de criar o vídeo eu escolho o modelo [...] o visual e a duração. Ao invés de tudo pelo canal. Pelo canal já deixo como está, mas se eu quiser refazer ou criar um novo [...] escolher manter o padrão do canal ou escolher outro". E: "não mexa em nada do que já funciona [...] é só uma ferramenta a mais para escolher na hora".

**Status:** done (12/11)

- [x] **No banco.** O vídeo ganha `tema_proprio` (pergaminho, satélite ou Atlas) e `duracao_propria` (60 ou 90 s). Os dois começam vazios, e vazio é o padrão do canal, como sempre foi. Os vídeos que já existiam ficam vazios.
- [x] **Nas etapas.** Elas leem o do vídeo e, sem ele, o do canal (`COALESCE` em `Etapas._video`), do mesmo jeito que o formato próprio do corte vertical (tarefa 24). O roteiro (limite de palavras), o quadro-chave (o pedido do visual e o `tema` do projeto) e o resto continuam lendo as mesmas chaves (`tema_mapa`, `duracao_short`).
- [x] **Ao criar.** `POST /api/canais/{id}/videos` aceita `visual` e `duracao`. Na tela, o bloco "Próximo vídeo", logo abaixo da lista de vídeos do canal, vale para o "Criar e começar" da pauta e para o "Novo vídeo" com título. O vídeo "com o meu material" e a ficha não usam a escolha.
- [x] **Ao refazer.** `PUT /api/videos/{id}/escolha` grava ou limpa a escolha (`null` volta ao padrão do canal). Na tela, o Refazer do Roteiro (visual e duração) e o do Quadro-chave (só o visual) abrem uma janelinha com a escolha atual do vídeo. As outras etapas continuam com o Refazer direto.
- [x] **Só o que o canal tem.** O visual só vale no estilo mapa e a duração só no vertical (400 nos outros); valor fora da lista dá 422.
- [x] **As versões de gancho** (tarefa 24) ficam com o visual e a duração do original.

O canal, os outros vídeos, os pedidos, o motor e os vídeos prontos não mudam.

Testes: `tests/servidor/test_visual_e_duracao_do_video.py`.
