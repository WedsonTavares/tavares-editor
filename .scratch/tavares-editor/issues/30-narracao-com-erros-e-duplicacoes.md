# 30: Narração com erros e duplicações

**O que construir:** relato do Wedson em 08/11, no Short 02: "a IA está dando erros na narração, duplicações". Investigar no pcprincipal, com o VoiceStudio e o áudio de verdade (no Linux a narração é de mentira).

**Bloqueado por:** 19 (precisa do pcprincipal).

**Status:** in-progress (a parte que dá para fazer sem o áudio de verdade foi feita em 08/11; falta reproduzir no pcprincipal)

- [ ] Reproduzir: abrir o vídeo, aba Narração, ouvir cada parte e anotar qual cena tem o erro, o que a voz disse e o que devia dizer.
- [ ] Ver se a conferência acusou: `audio/conferencia.json` (ou a lista da aba Narração) traz a nota e os motivos de cada parte. `servidor/conferencia.py: diferencas` acusa palavra trocada, pulada ou acrescentada, mas só com 3 letras ou mais. Uma repetição de palavra curta ("e e", "de de") passa sem aviso.
- [ ] Hipóteses a conferir:
    - o modelo (omnivoice, num_step 32) repete trechos em falas longas ou com pontuação estranha;
    - a fala de uma cena quebra no meio da frase;
    - a duração estranha que a conferência pede para ouvir.
- [ ] Corrigir com teste: se a repetição curta for o problema, `diferencas` passa a acusar a repetição de qualquer palavra; se for a fala, o pedido do quadro-chave (`servidor/pedidos/quadro-chave-mapa.md`) orienta a quebra.
- [ ] Refazer só a parte errada: aba Narração, "Refazer esta parte". Já existe.

**Feito no Linux (08/11):** o motor do mapa manda a fala de cada cena uma vez só, sem nova tentativa que some áudio; a duplicação não vem do caminho do texto até a voz. Ficaram cobertas, com teste, as três origens possíveis que o painel não pegava:
- **A voz repete palavra ou trecho.** `conferencia.diferencas` passa a acusar "repetiu '…'", para palavra curta também ("de de") e para trecho de até 4 palavras. A parte vai para você ouvir ou é refeita uma vez sozinha. A palavra "e" segue fora da comparação de propósito, porque o transcritor erra muito o "e", e por isso "e e" não aparece.
- **O Claude repete a fala entre cenas.** `servidor/repeticao.py: trechos_repetidos` compara as falas entre si e com o roteiro aprovado, pelo som: "Cilícia" e "Silícia" contam como iguais. Ele acha a emenda repetida (o fim de uma cena igual ao começo da seguinte, a partir de 3 palavras) e o trecho de 6 palavras ou mais dito mais vezes do que no roteiro. O quadro-chave sai desenhado e para com o aviso de onde está, e você aprova assim ou pede correção. Os ajustes da etapa 10 conferem do mesmo jeito.
- **O roteiro repete um trecho.** A linha da tabela ou o parágrafo colado duas vezes aparece com o lugar ("a linha S04b repete a linha S04", "o parágrafo 3 repete o parágrafo 1") e o texto; o trecho de 8 palavras ou mais dito duas vezes também, com onde aparece e o trecho como está escrito. Do roteiro só conta a fala: a coluna Narração (ou Fala, Locução, Texto) da tabela; sem tabela, os parágrafos fora de Fontes, Referências, Ajustes e Notas. Vale para o roteiro do Claude e para o escrito à mão.
- **Revisão em dois eixos, corrigida:** a parada para aprovar (qualquer aviso) volta a etapa ao começo do pedido; antes, depois de perguntas, reprovar retomava a sessão antiga e o pedido de correção se perdia. Nenhum aviso trava a etapa: todos param para você decidir. A repetição tripla ("fome fome fome") vira um aviso só.

- **Segunda revisão, corrigida:**
    - o aviso de fala repetida no ajuste se perdia quando a etapa parava para você ouvir uma parte (aprovar roda a etapa de novo, já sem o pedido); agora a etapa 10 confere a fala sempre, e o aviso vai junto de qualquer parada até o vídeo final, no mapa e no documentário;
    - o roteiro de verdade do Short 01 dava alarme falso, porque as Fontes conferidas repetem os números da S10;
    - o aviso mostra o trecho repetido como está escrito, mesmo no meio de uma seção longa;
    - palavra acrescentada em outro ponto não some mais atrás de uma repetição da mesma palavra (o filtro é pela posição);
    - os pedidos do quadro-chave e dos ajustes (mapa e documentário) dizem para não repetir fala entre cenas ou seções;
    - testes novos: ajuste do mapa com parada para ouvir, ajuste e quadro-chave do documentário, roteiro de verdade, tabela, Fontes e parágrafo colado no título.

**Falta no pcprincipal:** ouvir o Short 02 e confirmar qual das três era, ou se é outra coisa (pronúncia, número, sigla). Se for outra, anotar aqui o que a voz disse e o que devia dizer, e criar o teste.
