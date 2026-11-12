# 71: o roteiro que prende

**O que construir:** pedido do Wedson em 12/11, depois do vídeo 23 do Roma em Mapas ("Como César inventou um ano de 445 dias?"): "ficou com alguns erros no final e algumas inconsistências no roteiro. Agora o foco é 100% o roteiro: gancho, CTA, desenvolver bem, trazer uma questão no início para prender a pessoa [...] o início, o meio e o fim, e o fechamento e a amarração". E também: "cada trecho deve ser pensado, tanto na ordem quanto na sincronia". Sem mudar a edição, mas com os sons do pedido de like.

O que o vídeo 23 mostrou:

- **Título afirmativo.** "Júlio César mandou um ano durar 445 dias" saiu de uma pauta que era pergunta. O pedido mandava não repetir o molde dos títulos recentes, que eram pergunta.
  - A skill do Roma já pedia para evitar o título afirmativo com nome e medida.
  - 6 dos 7 títulos do modelo do Roma são pergunta.
  - O título afirmativo do Karl segurou 52,5%.
- **Número sem preparo.** Os noventa dias do conserto chegaram sem a fala dizer quanto o calendário estava atrasado.
- **Fim solto.** "O nome ficou até hoje: ano bissexto" não responde à pergunta do começo. A linha "O nome ficou até hoje:" não tinha nada para mostrar, e a tela ficou parada uns 2 s.
- **O pedido falado de like não volta.** No meio, fazia gente sair (tarefa 46, observação do Wedson em 10/11). No fim, saiu junto da queda para 52,5% (Karl). Os Roma 04 a 09 tinham o pedido no meio e seguraram de 64 a 70%, mas o Wedson viu a saída no gráfico de retenção. Sem o pedido falado, o CTA é o botão.

**Status:** done (12/11)

- [x] **Título em pergunta.** Ele é a primeira fala. Para variar, muda o começo da pergunta (Como, Por que, Quem, O que, Qual), não a forma. A segunda fala dá a tensão, antes de qualquer contexto. Está em `pedidos/roteiro.md`, em `pedidos/pacote.md` (quando não há Embalagem) e na skill da Fábrica.
- [x] **O meio.** Todo número da solução é preparado antes, no problema. Cada linha é pensada na ordem e na sincronia: cada uma vira uma cena, com o que mostrar naquele instante.
- [x] **O fecho amarra.** A última fala responde à pergunta do começo (`FIM_DO_SHORT`). Fato solto no fim não fecha. O Short continua terminando seco, sem pedido falado.
- [x] **Releitura antes de entregar.** O roteiro confere cinco pontos: a pergunta e a tensão, os porquês e as contas, cada problema com a resposta, o fecho e uma imagem por linha.
- [x] **O som do CTA.** O botão de curtir do meio continua sem fala e agora tem som: o pop na entrada e, no clique, o clique com o ding. CURTIR e INSCREVA-SE têm cada um o seu som (`assets/sfx/atlas/curtir`, feitos dos sons Kenney CC0 já aprovados). O quadro-chave e o PROJETO.md não pedem mais `"som": false` no Short. O documentário não muda.
- [x] **Skills dos canais**, com a liberação do Wedson: Roma em Mapas v3 → v4 e Lupa no Mapa v2 → v3, com as anteriores em `skill/versoes`.
- [x] Frases antigas travadas em `test_regras_sem_conflito.py`. Também corrigi duas frases da skill que ficaram velhas depois da tarefa 69: "o pacote lapida o título" e "o comentário fixado repete a pergunta do fim".

**Fica de fora (edição, a pedido):** na cena do "BIS SEXTO" do vídeo 23 (48 s), a chave vermelha do esquema sai como curva e passa por cima da borda do painel. É erro de desenho, a ver se o Wedson pedir.

Os vídeos prontos não mudam. Para o 23 seguir as regras novas: Refazer no Roteiro, que refaz a narração, o quadro-chave e a montagem.

Testes: `tests/servidor/test_roteiro_que_prende.py`, `tests/motores/test_motor_som_do_atlas.py` (o botão de curtir) e `tests/servidor/test_regras_sem_conflito.py`.
