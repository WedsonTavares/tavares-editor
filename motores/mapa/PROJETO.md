# Projeto do motor do mapa ilustrado (projeto.json)

Referência para escrever o `projeto.json` de um vídeo no estilo mapa ilustrado (formato Vertical, 1080x1920). Os exemplos vêm do Short 01 (Roma e os piratas), que o motor já renderizou.

## Campos do projeto

- `titulo`: o título do vídeo.
- `arquivo_saida`: o nome do MP4 (o painel preenche).
- `voz`: a voz do canal (o painel preenche; não precisa escrever).
- `fps` 30, `respiro_inicial` 0.3, `pausa_entre_cenas` 0.12, `respiro_final` 1.2, `palavras_por_minuto` 165, `legendas` true: use estes valores.
- `cenas`: a lista de cenas, na ordem da fala.

## Cada cena

- `id`: S01, S02, S03... (na ordem).
- `texto`: a frase como aparece na legenda (números em algarismos: "3 meses").
- `fala`: a mesma frase como a voz lê (números por extenso: "três meses").
- `camera`: [longitude, latitude, zoom]. Zoom 1 mostra o Mediterrâneo inteiro; 2,4 aproxima a Itália. O zoom vai de 0,95 a 8 (acima de 6 a imagem já perde um pouco de nitidez). O mapa cobre de -14 a 46 de longitude e de 0 a 72 de latitude. A primeira cena precisa de câmera; numa cena sem `camera`, a câmera fica onde estava na cena anterior.
- `elementos`: o que aparece na cena (lista abaixo).

## Quando cada elemento aparece (campos `em` e `ate`)

- `":fome"`: quando a palavra "fome" é dita nesta cena (pelo começo da palavra, sem acento).
- `":fome+0.3"`: 0,3 s depois da palavra.
- `"S03"`: no começo da cena S03; `"S03:fim"`: no fim dela; `"S03:rendem+1.0"`: 1 s depois da palavra "rendem" na cena S03.
- `"fim"`: o fim do vídeo. Um número solto conta em segundos a partir do começo da cena.

## Elementos

### territorio

Pinta um território no mapa (camadas disponíveis: roma_67ac). `fica`: continua até o fim; `entrada`: segundos do efeito de entrada.

```json
{"tipo": "territorio", "camada": "roma_67ac", "fica": true, "entrada": 0.6}
```

### frota

Grupo de navios (`tipo_navio`: pirata, romano ou cargueiro), espalhados perto da câmera ou em `pontos`. Aceita `eventos` (esmaecer, limpar, juntar, sumir).

```json
{"tipo": "frota", "tipo_navio": "pirata", "n": 80, "semente": 11, "em": "S01+0.2", "espalhar": 1.8, "fica": true, "tam": 44, "ate": "S15:rendem+1.0", "eventos": [{"tipo": "esmaecer", "em": "S06", "ate": "S06:fim", "alfa": 0.25}, {"tipo": "esmaecer", "em": "S16", "ate": "fim", "alfa": 0.0}, {"tipo": "limpar", "em": "S13:fecha", "dur": 3.2, "lon_de": -6, "lon_ate": 19.5}, {"tipo": "juntar", "em": "S14:fogem", "dur": 2.4, "para": [32.25, 36.12], "raio": 0.75, "so_leste_de": 19.5}, {"tipo": "sumir", "em": "S15:rendem", "dur": 0.6}]}
```

### zonas

As 13 zonas do Mediterrâneo, acendendo uma a uma (`passo` em segundos). Aceita `eventos` (pulsar, limpar).

```json
{"tipo": "zonas", "em": ":divide", "passo": 0.2, "ate": "S13:fim", "saida": 0.8, "z": 3, "eventos": [{"tipo": "pulsar", "em": "S12:juntas", "dur": 1.6}, {"tipo": "limpar", "em": "S13:fecha", "dur": 3.2, "lon_de": -6, "lon_ate": 19.5}]}
```

### titulo

Texto grande no alto da tela (`y` em pixels da tela 1080x1920).

```json
{"tipo": "titulo", "texto": "3 MESES?", "em": ":meses", "y": 300, "tam": 150}
```

### faixa

Faixa vermelha com texto curto, no estilo de manchete.

```json
{"tipo": "faixa", "texto": "FOME", "em": ":fome", "y": 520, "tam": 56}
```

### rotulo

Texto preso a um ponto do mapa (`pos` [longitude, latitude]; `desloc` em pixels).

```json
{"tipo": "rotulo", "texto": "ROMA", "pos": [12.48, 41.89], "desloc": [0, 92], "em": ":roma+0.15"}
```

### icone

Ícone (adesivo) num ponto do mapa. `cor` em hexadecimal; aceita `mover`, `pulsar`, `riscar` e `som`.

```json
{"tipo": "icone", "icone": "greek-temple", "pos": [12.48, 41.89], "tam": 120, "cor": "#a8261f", "em": ":roma"}
```

### seta

Seta animada de um ponto a outro do mapa; `curva` entre -0,5 e 0,5. `de` e `para` também aceitam um ponto da tela, `{"x": 840, "y": 1150}`, para apontar algo que não está no mapa (um cartão, um gráfico). A régua só aceita pontos do mapa.

```json
{"tipo": "seta", "de": [14.2, 37.45], "para": [12.29, 41.75], "em": ":sicilia+0.2", "cor": "#c8962e", "larg": 10, "curva": -0.2}
```

### regua

Régua que mede uma distância entre dois pontos do mapa, com o texto da medida.

```json
{"tipo": "regua", "de": [-5.4, 36.0], "para": [36.0, 36.6], "texto": "4.000 KM", "em": ":quase", "dur": 1.4, "desloc_y": -40}
```

### cartao

Cartão com linhas de números (ícone, número que conta, rótulo).

```json
{"tipo": "cartao", "em": "S10", "ate": ":dia", "y": 900, "linhas": [{"icone": "galley", "numero": 500, "rotulo": "NAVIOS", "em": ":500"}, {"icone": "pikeman", "numero": 120000, "rotulo": "SOLDADOS", "em": ":120.000", "forte": true}, {"icone": "cavalry", "numero": 5000, "rotulo": "CAVALEIROS", "em": ":5.000"}]}
```

### grafico

Gráfico de preço que sobe e depois cai (`queda`: quando começa a cair).

```json
{"tipo": "grafico", "em": ":dia", "queda": ":cai", "y": 900, "titulo": "PREÇO DA COMIDA"}
```

### medalhao

Retrato em medalhão com o nome de uma pessoa (`pos` em pixels da tela).

```json
{"tipo": "medalhao", "nome": "POMPEU", "pos": {"x": 540, "y": 1000}, "em": ":pompeu"}
```

### pergaminho

Pergaminho com texto (lei, decreto, data); `pos`, `larg` e `alt` em pixels da tela.

```json
{"tipo": "pergaminho", "texto": "LEX GABINIA\n67 a.C.", "pos": {"x": 540, "y": 560}, "em": ":gabinia", "larg": 520, "alt": 230}
```

### barras

Comparação em barras horizontais (`frac` de 0 a 1).

```json
{"tipo": "barras", "em": "S18", "y": 520, "ate": "fim", "barras": [{"rotulo": "PRAZO DA LEI", "valor": "3 ANOS", "frac": 1.0, "em": ":3"}, {"rotulo": "POMPEU", "valor": "< 3 MESES", "frac": 0.083, "em": ":precisou", "cor": "#3c7846"}]}
```

### escurecer

Escurece o mapa atrás dos elementos para dar destaque (`forca` de 0 a 1).

```json
{"tipo": "escurecer", "em": "S09", "ate": "S10:fim", "forca": 0.5, "z": 4.5}
```

### curtir

O botão de like (regra do pedido de like da skill): um por vídeo, na cena da frase do like do roteiro, com `em` na palavra do like como está no `texto` dessa cena (por exemplo `":like"` ou `":curte"`). Entra com um pop, leva um clique que muda a cor e sai. Dura `dur` segundos (padrão 1,6), sem passar do fim da cena. Fica logo acima da legenda; aceita `y` (pixels da tela) ou `pos`, `texto` (padrão "CURTIR"), `tam`, `cor` (a cor depois do clique), `som` (`false` tira o pop e o clique) e `volume`. O Short 01 não tem botão: o exemplo abaixo é de referência.

```json
{"tipo": "curtir", "em": ":like"}
```

## Ícones disponíveis

anchor, ancient-columns, aqueduct, arch-bridge, arrow-down, bread, campfire, caravel, castle, cavalry, centurion-helmet, chart, coins, cross-mark, crossed-swords, farmer, fire, galleon, galley, grain-bundle, greek-temple, handcuffed, hill-fort, hourglass, huts-village, laurels-trophy, mountains, person, pikeman, pirate-flag, plow, prisoner, quill-ink, roman-shield, roman-toga, scroll-unfurled, sea-cliff, sinking-ship, skull-crossed-bones, stone-bust, thumb-up, trireme, watchtower, wheat

## Limites

- Só existe a camada de território `roma_67ac` (Roma em 67 a.C.). Se o vídeo precisar de outro território ou de uma região fora do mapa, pergunte ao Wedson antes (perguntas.json).
- Um estilo só do começo ao fim: nada de fotos ou outros estilos no meio.
