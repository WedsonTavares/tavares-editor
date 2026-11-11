# 53: O visual satélite do mapa (globo e mapa da NASA, o mundo inteiro)

**O que construir:** pedido do Wedson em 10/11, com uma imagem do Brasil em satélite (mata, cerrado, o oceano com a profundidade em azul, os estados em linhas finas e o país com contorno branco e brilho): "é possível atingir isso?"; "quero o globo com esse nível no começo; se começar moderno, tem que ser moderno no Short todo"; "não esqueça o globo animado".

**Bloqueado por:** nada.

**Status:** done (10/11)

- [x] Os dados, de domínio público: NASA Earth Observatory, Blue Marble: Next Generation com relevo e batimetria (julho de 2004, 21600x10800), e Natural Earth 1:50m (países e estados). `scripts/gerar_satelite.py` faz os arquivos em `motores/mapa/assets/satelite/` (28 MB): o mundo em 32 blocos (lidos só onde o vídeo passa), a textura do globo com as fronteiras e as fronteiras de países e estados (com os nomes em português).
- [x] O motor, com `"tema": "satelite"` no projeto: o mapa plano é montado para a região que as câmeras mostram, em qualquer lugar do mundo, na mesma projeção e com o mesmo sentido de zoom do pergaminho (o globo mergulha sem pulo), com as fronteiras finas desenhadas a cada quadro (nítidas em qualquer zoom). O globo animado da abertura é a Terra de satélite girando no espaço, com estrelas e a atmosfera azul. O território do pergaminho (roma_67ac) e a frota vão para a nova projeção; as zonas ficam só no pergaminho.
- [x] O elemento `destaque`: o contorno de um país ("pais": "Brasil") ou de um estado ("estado": "Bahia"), branco com brilho, correndo em volta da fronteira, e um véu sutil por dentro. Vale nos dois visuais.
- [x] O canal de mapa escolhe o visual ("Visual do mapa": pergaminho ou satélite), o painel põe o tema no projeto, a validação aceita o mundo inteiro no satélite, o pedido do quadro-chave explica o visual, e o pacote põe o crédito "Mapa: NASA Earth Observatory (Blue Marble) e Natural Earth." O Roma em Mapas continua no pergaminho até você trocar.
