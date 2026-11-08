# 28: O roteiro conta a mesma história do original

**O que construir:** pedido do Wedson em 08/11, antes do Short 02 do Roma em Mapas: "se vai olhar o canal original na qual é a referência ... posso pedir revisão pra ele seguir com mais rigor a referência na questão da história? Visualmente pode ser mais flexível sem sair do escopo, mas a história deve ser a mesma, mesmo que com outras palavras e tradução."

**Bloqueado por:** 27 (vídeo criado da pauta).

**Status:** done

- [x] Antes do roteiro de um vídeo criado de uma pauta com original, o painel acha o vídeo no canal modelo pelo título (aba de Shorts, depois a de vídeos), pelo yt-dlp, sem baixar vídeo, e grava a legenda em inglês em `original.md`, com o link, as views e a duração quando o YouTube informa. O título igual vale antes do parecido; com mais de um parecido, o painel não chuta.
- [x] O pedido do roteiro manda contar a mesma história do original: os mesmos fatos, na mesma ordem, o mesmo gancho, a mesma virada e o mesmo fecho, com outras palavras em português e sem tradução ao pé da letra. Comparação para o público brasileiro só como acréscimo, sem mexer na história. Os fatos são conferidos em fonte, e o visual fica livre dentro do estilo do canal.
- [x] Sem achar o original (ou com o yt-dlp falhando), o roteiro segue com a pauta e o `CONTEXTO.md` registra por quê; rodar de novo tenta outra vez.
- [x] Aba Original no Monitor, ao lado de Roteiro, para comparar.
- [x] Para cobrar mais rigor: Conversa do vídeo, Pedir correção no Roteiro; o Claude compara com o `original.md`, que está na pasta.

**Revisão em dois eixos, corrigida:** título igual antes do parecido, e nada de chute entre parecidos; só a legenda em inglês, e a que chegou vale mesmo se o yt-dlp sair com erro (um 429); o cabeçalho do YouTube (Style, ::cue) fica fora do texto e fala que é só número fica; link certo para vídeo longo; com o painel fechando, o yt-dlp não roda mais e nada de "não achei" falso; o título do original vem do `pautas.json`, não do texto do `pauta.md`; a regra da mesma história mora em `pedidos/mesma-historia.md`; a aba Original não mostra resposta atrasada do Roteiro.
