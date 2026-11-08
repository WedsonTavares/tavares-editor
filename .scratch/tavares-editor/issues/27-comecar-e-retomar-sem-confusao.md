# 27: Começar e retomar sem confusão

**O que construir:** pedidos do Wedson em 08/11, depois do primeiro uso. Ele não conseguiu começar o Short 02 do Roma em Mapas: mandou mensagem na Conversa, clicou em Retomar e nada andou. "Tá bem confuso a parte de iniciar a criação, seja nova ou se é algo em andamento." Também achou confusa a janela de Novo canal, e pediu ajustes na Fila e na barra de cima.

**Bloqueado por:** 15 (pautas trazidas), 26 (Conversa).

**Status:** done

- [x] Barra de cima: o nome de quem está usando no lugar de "Tavares Editor" (o nome do painel já está na aba da janela) e sem o nome repetido à direita.
- [x] Fila: no meio do topo, a situação e como retomar (rodando, pausada com itens, esperando conta até tal hora, falhou). Clicar num bloco mostra a situação dele: o estado real da etapa (um bloco "concluído" pode ter deixado a etapa esperando conta, resposta ou aprovação), o motivo da falha e o que fazer.
- [x] Monitor do canal: "Pautas para fazer" (as do `pautas.json`), cada uma com Criar vídeo. O vídeo nasce com a pauta em `pauta.md` na pasta, e o roteiro segue os fatos e confere o que a pauta marca como "a conferir".
- [x] Cada vídeo do canal mostra em que etapa está e o próximo passo, com Continuar.
- [x] Rodar com a fila pausada avisa e oferece Retomar ali mesmo.
- [x] Novo canal: só os estilos que funcionam no formato escolhido (os outros num "Chegam depois" fechado), vozes em português primeiro, e o aviso de que vídeo novo num canal que já existe começa pelo canal no Estúdio.
- [x] O Claude da Conversa sabe esses caminhos do painel e indica o lugar certo.

**Como ficou:** a barra mostra o nome do perfil no lugar de "Tavares Editor". Na Fila, o meio do topo mostra a situação (`tela/src/situacaoDaFila.ts`), e clicar num bloco mostra a dele, com o estado real da etapa (`etapa_estado`, `mensagem` e `terminado_em` no `/api/fila`). O Monitor do canal tem "Vídeos do canal" (cada um com a etapa em que está), "Pautas para fazer" (`/api/canais/{id}/pautas`; "Criar e começar" cria o vídeo com `pauta.md` e põe o roteiro na fila) e "Vídeo com outro título". O roteiro segue a `pauta.md` e confere o que ela marca. O aviso "fila pausada" com Retomar aparece no canal e no vídeo. No Novo canal, só os estilos que funcionam, as vozes em português primeiro e o aviso sobre vídeo em canal existente. A conversa do canal recebe os vídeos, as pautas e o mapa do painel, e responde em texto simples.

**Revisão em dois eixos, corrigida:** a pauta guarda o id e a pasta do vídeo, e só conta como feita enquanto esse vídeo existe com a mesma pasta (apagar devolve a pauta; id reaproveitado não confunde); pauta com `aprovada: false` não aparece; campo de tipo estranho no `pautas.json` não derruba a lista; a marca só é gravada depois do banco; "Criar e começar" recusado abre o vídeo mesmo assim; o vídeo da pauta leva o número dela quando está livre (a pauta 02 vira o vídeo 02), e o cartão avisa quando o número está com outro vídeo; o cartão do vídeo diz o próximo passo e tem Continuar; o roteiro recebe como exemplo o roteiro aprovado mais recente do canal (no Roma em Mapas, o do Short 01); o avatar voltou à direita, sem o nome; vozes "pt_BR" contam como português.
