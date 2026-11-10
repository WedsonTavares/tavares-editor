# 42: A pesquisa de nichos ampla e precisa (quentes e aquecidos, 12 a 15 dias)

**O que construir:** pedido do Wedson em 09/11: "o inspetor [a pesquisa de nichos] precisa ter uma visão ampla e geral e muita precisão na hora de capturar nichos quentes", com a busca de 12 dias (no máximo 15), "trazer os nichos quentes e aquecidos", perguntar antes se é um nicho ou o geral, e trazer os temas dos nichos. "Só refinamento e um poder absurdo, com eficiência"; nada do que funciona pode quebrar.

**Bloqueado por:** nada.

**Status:** done (09/11)

O diagnóstico (09/11): o que a pesquisa mostrava era confiável (a idade do canal conferida pela API), mas ela enxergava pouco: a geral tinha 8 termos (história, Bíblia, "explained", "what if"); pedia 3 vídeos com 100 mil, uma regra para canal de 3 semanas (a onda de GTA 6 que o Claude do Cowork achou, com o melhor Short em 83 mil, não aparecia nem como promissora); mostrava canais soltos, não nichos. E, conferido ao vivo com o yt-dlp 2026.10.26, a busca do yt-dlp com o filtro "Shorts deste mês" (`EgQIBBAJ`) já devolvia a busca vazia: a parte gratuita não achava nada.

- [x] A pergunta antes de pesquisar: **Geral** (todos os temas) ou **Um nicho** (o tema que você digitar). Dentro de um nicho que já existe, é sempre um nicho.
- [x] Janela padrão de 12 dias, de 7 a 15. Pesquisar de novo uma pesquisa antiga (de 21 dias) vale, com 15.
- [x] Visão ampla: a geral olha 59 temas de várias áreas (jogos, história, curiosidades, ciência, finanças, IA, carros, animais, mistério e mais) em inglês, espanhol, alemão e francês, pelo yt-dlp ("os vídeos desta semana, os mais vistos", `CAMSAggD`, conferido ao vivo), sem gastar cota. A busca paga da API (Shorts e vídeos da janela, os mais vistos) fica em 8 temas principais. Três falhas seguidas do yt-dlp param a busca dele com aviso; uma solta, não.
- [x] Bola de neve: os 5 canais quentes mais rápidos ganham uma busca com o título do vídeo que estourou neles, e a pesquisa acha os canais vizinhos da mesma onda (como os 35 canais de GTA). O canal velho que reaparece não é lido de novo.
- [x] Critério por velocidade: quente com 10 mil views por dia desde a criação ou um vídeo com 100 mil; aquecido com 2 mil por dia ou um vídeo com 20 mil. Os quentes podem virar canal modelo; os aquecidos ficam para acompanhar (regra da Fábrica: sucesso isolado pode ser sorte).
- [x] Nichos com temas: o Claude junta os canais aprovados em nichos, com 2 a 6 temas que estão dando certo, o porquê e o ângulo para o Brasil. A tela e o relatório mostram os nichos no topo (quente ou aquecido, quantos canais novos, as views por dia somadas).
- [x] Continua igual: a conferência da idade pela API, o filtro da Fábrica, a validade de 7 dias, escolher o canal modelo e as pesquisas guardadas antes (abrem como antes, sem calor nem nichos).
- Custo de uma pesquisa geral: cerca de 2.400 unidades da cota (de 10.000 por dia) e de 5 a 10 minutos.
