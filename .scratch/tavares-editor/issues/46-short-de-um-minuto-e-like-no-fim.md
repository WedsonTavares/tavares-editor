# 46: O Short de até 1 minuto e o pedido de like falado no fim

**O que construir:** pedidos do Wedson em 10/11: "precisamos encurtar os vídeos até 1 minuto"; "a pedida de like no meio do vídeo está fazendo as pessoas ejetarem: vamos colocar para pedir o like no fim do vídeo, e no meio coloca só um pedido de like sem áudio, só aquele botãozinho".

**Bloqueado por:** nada.

**Status:** done (10/11)

- [x] Short de até 1 minuto: até 150 palavras de fala (uns 55 s de voz, mais as pausas), contando a pergunta e o like do fim. Regra na skill e no pedido do roteiro; se o roteiro de um vídeo vertical passar, o painel pede ao Claude, na mesma sessão, uma rodada de corte (`pedidos/roteiro-de-um-minuto.md`); se continuar longo, a etapa para com o aviso. O Longo e o roteiro escrito à mão não mudam.
- [x] O pedido falado de like e inscrição foi para o fim, junto da pergunta para os comentários.
- [x] No meio, só o botão (CURTIR e INSCREVA-SE) na tela, sem fala e sem som: no mapa, um `curtir` com `"som": false` logo depois do primeiro momento de valor (e outro no fim, com a frase); no documentário, o `curtir` ganhou `"som": false`.
