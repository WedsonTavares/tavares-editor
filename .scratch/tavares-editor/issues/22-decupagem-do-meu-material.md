# 22: Decupagem do meu material

**O que construir:** O Claude lê a transcrição e a skill do canal e propõe o roteiro de edição: o que fica, o que sai (erros, repetições, silêncios) e por quê, a ordem e as cenas de apoio. Você aprova ou reprova com comentário. Decisão Q38.

**Bloqueado por:** 20, 21 (o esquema do roteiro de edição), 05.

**Status:** done

- [x] A etapa 7M entra na fila depois da 6M, com um pedido versionado que carrega o CONTEXTO.md e a skill do canal.
- [x] O roteiro de edição é validado pelo esquema do motor de edição. Se for inválido, a etapa falha com o erro em português.
- [x] Monitor: lista dos trechos com a transcrição, tocando cada trecho do arquivo original.
- [x] Aprovar libera o quadro-chave. Reprovar com comentário refaz a decupagem e guarda a versão anterior.
- [x] Opção "tirar também cortes verticais": a decupagem marca os trechos que viram vídeos verticais filhos (a montagem deles entra na tarefa 24).

## Comments

- 08/11/2026, feita no Linux:
  - a etapa 7M (`Etapas._executar_decupagem`) entra na fila sozinha depois da 6M. O pedido (`servidor/pedidos/decupagem.md`) leva o CONTEXTO.md e a skill do canal, a lista do material medido, o caminho das transcrições, o formato do canal e a referência do roteiro (`motores/edicao/ROTEIRO.md`). A legenda fica no padrão, a não ser que o Wedson peça outra coisa;
  - o roteiro de edição é conferido pelo esquema do motor (`servidor/roteiro_de_edicao.py`) e pelo formato do canal; inválido, a etapa falha com o motivo em português;
  - o esquema ganhou `cortes` (o que saiu e por quê) e `verticais` (os cortes verticais filhos, com os ids dos trechos);
  - a aba Decupagem do vídeo (`tela/src/componentes/Decupagem.tsx`): os trechos com o que é dito em cada um, o motivo, as cenas de apoio e o zoom, e "Tocar", que toca o pedaço do arquivo original (o navegador para no fim do trecho). Mostra também o que saiu, com o motivo, e os cortes verticais. Os tempos vão com o décimo de segundo;
  - aprovar libera o quadro-chave (8M); reprovar com comentário refaz com o pedido e guarda o roteiro anterior em `versoes/`;
  - "tirar também cortes verticais": a caixa fica na aba Decupagem, só no Longo (no Vertical, a API recusa). Marcada, o pedido manda o Claude marcar os cortes verticais filhos. A montagem deles é a tarefa 24;
  - conferido pela tela, com o painel aberto: o envio, a 6M, a 7M e a aba Decupagem tocando o trecho.
- 08/11/2026, revisão (padrões e spec), corrigida no mesmo dia:
  - a correção pela Conversa parte do roteiro aprovado: ele volta de `versoes/` para a pasta, e o pedido manda mudar só o que foi pedido. "Legenda verde" muda só a legenda; os trechos e os cortes ficam (teste);
  - a aba mostra o estilo da legenda ("padrão" ou o que mudou) e como pedir a troca; a caixa dos cortes verticais veio para a Decupagem, e marcada depois da 7M oferece "Refazer a decupagem com isso" (uma correção, partindo do roteiro anterior). Com a 7M rodando, a troca é recusada;
  - todo trecho e todo corte precisam dizer por quê; a 7M não roda com material novo que a 6M ainda não mediu; o pedido cita a skill fabrica-videos-dark e leva a skill do canal (teste), sem "ele" (a esposa também tem perfil);
  - "Tocar" de novo no mesmo trecho recomeça; formato que o navegador não toca dá aviso; os tempos usam o mesmo marcador do player (com o décimo);
  - `opcoes.json` quebrado ou que não é objeto não derruba nada (e é gravado de uma vez); o roteiro salvo em ANSI dá erro em português.
- Para mudar a legenda de um vídeo: na Conversa do vídeo, "Pedir correção" na Decupagem, com o que quer (por exemplo, "legenda verde, uma palavra por vez").
