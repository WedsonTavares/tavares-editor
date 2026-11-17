# 36: Narração em blocos, com entonação contínua

**O que construir:** o motor do mapa sintetiza cada cena sozinha (20 a 30 frases por Short). A entonação recomeça a cada frase, e qualquer defeito da voz se repete em todas (tarefa 30). Narrando várias cenas de uma vez e cortando pelo tempo de cada palavra, a fala sai contínua.

**Bloqueado por:** nada.

**Status:** done (09/11, no pcprincipal); **substituída em 17/11 pela narração frase por frase** (o corte do bloco caía no silêncio de dentro da palavra: o "caídas" do vídeo 10, o "mapa" e o "certo" do vídeo 16 do Lupa no Mapa). Pedido do Wedson: "gera frase por frase isolada e depois junta".

- [x] As cenas sem áudio, seguidas, são narradas em blocos (até 4 cenas ou uns 350 caracteres).
- [x] O bloco é transcrito com o tempo de cada palavra e cortado no silêncio entre a última palavra de uma cena e a primeira da seguinte, com um fade curto para não estalar. Cada cena continua com o seu WAV: conferência, "Refazer esta parte" e montagem não mudam.
- [x] Se o corte não for seguro (a palavra da emenda não aparece na transcrição), as cenas desse bloco são narradas uma a uma, como antes.
- [x] "Refazer esta parte" narra só a parte (um bloco de uma cena).
