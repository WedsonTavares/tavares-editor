# 30: Narração com erros e duplicações

**O que construir:** relato do Wedson em 08/11, no Short 02: "a IA está dando erros na narração, duplicações". Investigar no pcprincipal, com o VoiceStudio e o áudio de verdade (no Linux a narração é de mentira).

**Bloqueado por:** 19 (precisa do pcprincipal).

**Status:** ready-for-human (a parte que dá para fazer sem o áudio de verdade foi feita em 08/11; falta ouvir no pcprincipal)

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

**Causa achada no pcprincipal (09/11), no Short 03 ("Como Roma secou um lago para plantar", vídeo 05):** era outra coisa, e não estava no roteiro nem no painel. 24 das 30 partes saíram com sobra no começo ("utilizada por uma frota portuguesa", "organizada por uma frota", "pesada", "zada") e com as primeiras palavras comidas ("pulou 'eles abrem'", "pulou 'a lama'").
- A voz era a "IA top" (perfil `3817d54a`). O texto da amostra do perfil termina em "...jamais organizada **por uma frota portuguesa**.", mas a amostra (17,9 s) acaba em "organizada". O transcritor do VoiceStudio inventou o fim da frase ao salvar o perfil (na transcrição com tempos, as 4 palavras têm duração zero, no último instante).
- Com amostra de até 20 s, o VoiceStudio passa esse texto ao OmniVoice como "o que a amostra fala" (`tts_backend.omnivoice_ref_text`). O modelo fala as 4 palavras que faltam na amostra no começo da parte nova, e elas comem o tempo da fala. Acima de 20 s o VoiceStudio ignora o texto (a "IA", de 52 s, não tem esse defeito).
- Provado com a mesma frase (S16 e S27): pelo perfil como está, "... utilizada por uma frota portuguesa. Eles abrem dezenas de poços do alto até o túnel" e "Tope tudo e o lago volta devagar"; com o texto sem a sobra, ou com a amostra cortada em "europeia.", as duas saem perfeitas.
- O roteiro e a fala estavam limpos: os números e siglas ("41 d.C.", "30.000") ficam só no texto da tela; a fala que vai para a voz vem por extenso.
- Segundo defeito, no Short 02 (vídeo 03): o perfil "IA" está marcado como **English** no VoiceStudio, e o painel copiava o idioma do perfil para o projeto. A fala em português foi gerada como inglês.

**Corrigido no painel (09/11), com teste:**
- `servidor/amostra_da_voz.py`: antes de narrar, o painel transcreve a amostra da voz (com o tempo de cada palavra, no idioma que o transcritor achar) e compara com o texto do perfil. Palavra de duração zero conta como inventada. Com 3 palavras ou mais do texto que a amostra não fala, a narração nem começa e a etapa diz qual voz, qual trecho e como corrigir no VoiceStudio. Amostra acima de 20 s e perfil sem texto não são conferidos (o VoiceStudio não usa o texto). Conferido nos 6 perfis do pcprincipal: só a "IA top" é acusada.
- A narração sai sempre em português (`voicestudio.IDIOMA_DA_NARRACAO = "pt"`), qualquer que seja o idioma do perfil; o projeto antigo marcado em outro idioma volta ao português antes de narrar (vale para o "Refazer esta parte" e para os ajustes).

**Falta (Wedson):** corrigir o texto da amostra da "IA top" no VoiceStudio (tirar "por uma frota portuguesa", deixando "...jamais organizada.") e refazer as partes do Short 03. Um "Refazer esta parte" basta: a conferência acusa as outras que não passaram e refaz todas uma vez.
