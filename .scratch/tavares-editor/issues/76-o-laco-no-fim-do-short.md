# 76: o laço no fim do Short e o rótulo na palavra certa

**O que construir:** pedido do Wedson em 12/11, depois do El Niño refeito.
- "Que quando o vídeo acabe, ele tenha um final com uma pergunta, ou que o final dele encaixe com o começo, ou seja, o frame ali que pareça que o vídeo acabou, mas na verdade ele reiniciou e a pessoa nem percebeu. Isso é muito usado para girar o vídeo várias vezes."
- Ao aprovar: "a última volta à câmera e ao título da primeira. Só que a imagem, a transição, o contexto e o frame devem ficar tão bem sincronizados que a pessoa nem perceba que o vídeo reiniciou [...] a pergunta do final deve continuar e já engatar ali, de algum jeito, para que o final engate no início sem que a pessoa perceba".
- Também: "teve um bugzinho de tempo quando fala 'e a costa seca', e o final ficou meio estranho, os 2 últimos segundos".

**O que se viu no El Niño refeito:**
- **Os 2 últimos segundos.** A voz acaba em 76,1 s, e sobra 1,4 s sem fala: a música some e a tinta laranja segue se espalhando. São o `respiro_final` de 1,2 s, mais a pausa entre cenas, mais a saída de 1,5 s da música.
- **A costa seca.** O rótulo "mar frio" entrou na palavra "costa", 0,6 s depois de "frio". Além disso, o roteiro escreveu "a costa, seca", e a vírgula faz a voz parar.

**Status:** done (12/11)

- [x] **Roteiro (`FIM_DO_SHORT`).** A penúltima fala é o fecho, que responde à pergunta da primeira. A última é a ponte: até oito palavras, nascidas da resposta, que devolvem a pergunta sem fechá-la e terminam em dois-pontos. Quem a completa é a primeira fala, o título ("E tudo volta à mesma pergunta:" e, do começo, "El Niño 2026: o que acontece se o vento do Pacífico parar?"). A releitura confere que as duas soam como uma frase só. O corte para 1 minuto mantém a ponte.
- [x] **Quadro-chave, revisão do desenho e PROJETO.md.** No Short, a última cena (a ponte) volta à câmera e ao título da S01, sem botão, faixa nova nem painel. No vídeo longo, o fim continua como era.
- [x] **O painel marca o laço.** O quadro-chave do Short grava `"laco": true` (`validar_e_completar(..., laco=)`), e o ajuste mantém o que o vídeo já tinha. A IA não decide isso. Os vídeos feitos antes ficam sem laço.
- [x] **O motor, com `laco`:**
  - o vídeo acaba 0,35 s depois da última palavra falada;
  - os últimos 0,4 s se fundem no primeiro quadro, então o último quadro é o primeiro;
  - a música começa 0,4 s depois do início da faixa e, no fim, se funde no começo dela, sem sumir nem entrar devagar: quando o vídeo recomeça, ela continua do ponto em que parou.

  - **com a abertura no globo**, a volta ao planeta: o Wedson pediu depois que a emenda "não deve ser brusca, deve fazer sentido, uma conexão com a outra". Nos últimos 2,2 s, enquanto a voz diz a ponte, a câmera sai do mapa até o planeta inteiro e gira até o ponto de onde o globo da S01 parte (`preparar_volta_do_laco`), e o vídeo recomeça girando de volta para o assunto. A emenda vira uma viagem, como as outras. Ela leva um whoosh só.

  Sem `laco`, nada muda.
- [x] **Defeito da abertura no globo, achado no caminho.** Nos vídeos que abrem no globo, os primeiros 0,3 s (o respiro do começo) mostravam o mapa plano do destino, e o vídeo pulava para o planeta. Agora o globo está na tela desde o primeiro quadro, parado no ponto de partida (`globo_em`). Isso vale para todo vídeo montado ou remontado a partir de agora.
- [x] **A revisão do desenho confere o rótulo e a etiqueta.** Os dois entram na palavra que nomeiam, com no máximo 0,35 s de diferença. O texto com número fica de fora, e o que não aparece na fala da cena também. No projeto real do El Niño, a verificação deu exatamente 1 aviso, o "mar frio" na S06.
- [x] **Skills.** A da Fábrica foi atualizada, e as dos canais também, com a liberação do Wedson: Roma em Mapas v5 e Lupa no Mapa v4, com as anteriores em `skill/versoes`.
- [x] **Frases antigas travadas** em `test_regras_sem_conflito.py`: "No Short, é ali que o vídeo acaba", "O vídeo termina no fecho da história, seco", "O Short termina no fecho, seco" e "Fechamento: a última cena termina limpa".

**O que se sabe e o que não se sabe:**
- **O que se sabe:** desde março de 2025, cada vez que o Short recomeça conta como view, e o laço pode levar a média assistida acima de 100%.
- **O que não se sabe:** o YouTube não diz que premia o laço; é prática de criadores.
- **Como medir:** pelo Placar, comparando o visto x deslizado e a retenção dos vídeos com laço contra os sem laço.

Testes: `tests/motores/test_motor_laco.py`, `tests/motores/test_motor_rotulo_na_palavra.py`, `tests/servidor/test_laco_no_projeto.py`, `tests/servidor/test_roteiro_que_prende.py` e `tests/servidor/test_regras_sem_conflito.py`.

**Para o El Niño de hoje:** use o Pedir ajuste (etapa 10), com "na S06, o rótulo 'mar frio' entra em 'frio', e tire a vírgula de 'a costa, seca'". Para ganhar também o laço, refaça a partir do Roteiro.
