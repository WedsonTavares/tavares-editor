# 69: o fim e a abertura do Short, e as métricas que decidem um Short

**O que construir:** pedido do Wedson em 12/11, depois da análise que a IA do YouTube fez dos dois canais: "pode aplicar isso e vamos otimizar esse sistema [...] tudo com base em evidências". Antes, ele aprovou o antes e depois de cada mudança.

As evidências, dos nossos próprios números:

- Os Shorts 01 a 09 do Roma em Mapas terminam no fecho da história, sem pergunta nem pedido de like. Eles seguraram de 64 a 70% das pessoas, com 4,7 a 9,7% de curtidas.
- O Short do Karl, no Lupa no Mapa, abre com uma afirmação e termina pedindo o like. Ele segurou 52,5%, com 2,8% de curtidas.
- Os modelos dos dois canais terminam sem pedido. Os Roma 10 a 20 seguiram a regra de 10/11 (pergunta e like no fim).
- O "Como Roma secou um lago para plantar?" fez 1.536 views, 37% do canal.
- Os títulos publicados ganharam hashtags à mão no Studio (#pompeu num vídeo que não fala dele). Os do pacote do painel não têm.

No YouTube:

- O "visto x deslizado" (viewed vs. swiped away) é a métrica oficial do feed de Shorts.
- Desde 31/03/2025 a view do Short conta no primeiro quadro. A view engajada é a que vale para monetizar.
- O teste de título (Test & Compare) não existe para Shorts.

**Status:** done (12/11)

- [x] **O Short termina no fecho, seco.** A fala não tem pergunta nem pedido de like ou inscrição (`FIM_DO_SHORT`, `fim_do_video` em `servidor/etapas.py`). A pergunta para os comentários vai na nova linha "Comentário fixado" da Embalagem, e o pacote a usa no comentário fixado. No meio do vídeo, o botão de curtir continua em silêncio. No fim, não entra botão (quadro-chave do mapa e PROJETO.md). O vídeo longo (documentário) continua igual: pergunta e like falados no fim.
- [x] **A primeira fala é o título, palavra por palavra.** É uma curiosidade sem a resposta, com a palavra-chave nas primeiras oito palavras: o que o feed mostra por cima do vídeo é o que se ouve nos três primeiros segundos. O pacote usa esse título como está e só muda a grafia.
- [x] **Lembrete no Pacote:** publicar o título como está. Hashtag não vai no título; as da descrição já estão certas.
- [x] **As pautas olham o nosso canal.** O pedido das pautas traz os três vídeos do canal com mais views na leitura mais nova, com a parte do canal de cada um (`metricas.os_que_pegaram`), e pede de 3 a 5 variações do mais visto. Sem leitura, segue o modelo.
- [x] **A aba Métricas guarda o que decide um Short:** visto x deslizado (%) e views engajadas, digitados do Studio, ao lado da retenção e da taxa de cliques. Tudo fica no histórico com a data (`gravar_do_studio`).
- [x] **O Placar mostra, sozinho, como cada vídeo abre e termina.** A abertura ("pergunta" ou "afirmação") sai da primeira fala do roteiro aprovado; o fim ("pede like", "pergunta" ou "fecho"), da última (`metricas.abertura_e_fim`). Ao lado ficam as views, as engajadas e o visto x deslizado, para comparar com número.
- [x] **Skills dos canais**, pelo versionamento do painel: Lupa no Mapa v1 → v2 e Roma em Mapas v2 → v3. As versões anteriores ficaram em `skill/versoes`.
- [x] A skill da Fábrica (`skills/fabrica-videos-dark/SKILL.md`) ganhou a regra nova. As frases antigas estão travadas em `tests/servidor/test_regras_sem_conflito.py`.

Os vídeos já feitos não mudam. Só os roteiros novos, ou um Refazer no roteiro, seguem a regra.

Testes: `tests/servidor/test_fim_e_abertura_do_short.py`, `tests/servidor/test_pautas_do_que_pegou.py`, `tests/servidor/test_metricas_dos_shorts.py` e `tests/servidor/test_regras_sem_conflito.py`.

**Depois, com números:** comparar no Placar os Shorts novos (abrem com o título e terminam no fecho) com os 10 a 20 do Roma. O teste de gancho (tarefa 24) fica para quando houver views o bastante.
