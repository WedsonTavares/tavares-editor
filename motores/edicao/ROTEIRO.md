# Roteiro de edição (roteiro-de-edicao.json)

O que o motor de edição monta a partir do material do vídeo. Fica na pasta do vídeo. Os arquivos são caminhos dentro de `material/`, por exemplo `gravacoes/camera.mp4`. O painel confere o roteiro antes de montar (`servidor/roteiro_de_edicao.py`): campo com erro de digitação, arquivo que não está no material e trecho que passa do fim do arquivo são recusados com o motivo.

## O roteiro

- `titulo`: o título do vídeo.
- `formato`: `"vertical"` (1080x1920) ou `"longo"` (1920x1080).
- `arquivo_saida`: o nome do MP4 (opcional; sem ele, sai do título).
- `legenda`: `true` (o padrão) põe a legenda palavra por palavra, pela transcrição da etapa 6M, no estilo de sempre: Montserrat Black, branca, com a palavra da vez em amarelo, 3 palavras por vez no Vertical (6 no Longo) e um pulinho na entrada de cada bloco. `false` tira a legenda. Só troque o estilo quando o Wedson pedir, e só neste vídeo, com um objeto que muda apenas o que ele pediu:
    - `fonte`: `Montserrat-Black` (padrão), `Montserrat-ExtraBold`, `Montserrat-SemiBold`, `Cinzel-Black` ou `Cinzel-Bold`;
    - `cor`, `destaque` (a palavra da vez) e `contorno`: em `#RRGGBB`;
    - `palavras_por_vez` (1 a 8), `tamanho` (em pixels da tela de 1080), `altura` (a distância da base, de 0,05 a 0,9 da tela), `maiusculas` e `pop` (`true` ou `false`).

  Exemplo: `"legenda": {"destaque": "#22CC55", "palavras_por_vez": 1}` deixa o resto no padrão.
- `musica`: `{"arquivo": "musicas/trilha.mp3", "volume": 0.12}` (opcional). Ela abaixa sozinha quando há fala e some nos 2 últimos segundos.
- `trechos`: a lista, na ordem do vídeo.

## Cada trecho

- `id`: T01, T02, T03...
- `arquivo`: uma gravação, um áudio ou uma foto do material.
- `inicio` e `fim`: em segundos, no arquivo (gravação e áudio). Use a transcrição em `material/transcricoes/` para achar o começo e o fim de cada fala.
- `dur`: só para foto, quanto tempo ela fica na tela. A foto entra com uma aproximação lenta.
- `legenda`: `false` tira a legenda deste trecho.
- `enquadramento`: no Vertical, `"rosto"` (o padrão) segue o rosto quando a gravação é deitada; `"centro"` fica no meio, para gravação de tela.
- `zoom`: zoom de ênfase, `[{"em": 2.0, "dur": 1.0, "escala": 1.15}]`. O `em` conta do começo do trecho; `escala` vai de 1 a 2.
- `apoio`: cenas de apoio por cima, `[{"arquivo": "fotos/coliseu.jpg", "em": 0.5, "dur": 2.0, "layout": "cima"}]`.
    - `"cima"`: no Vertical, a cena fica na metade de cima e você na de baixo; no Longo, a cena ocupa a tela e você fica num quadrinho no canto.
    - `"tela-cheia"`: a cena cobre a tela toda.
    - `inicio`: num vídeo de apoio, de onde ele começa no arquivo (padrão 0). A cena de apoio é foto ou vídeo, nunca áudio.
    - Enquanto a cena está em cima, a legenda sobe para a linha do meio, para não cobrir a boca.
- `motivo`: por que o trecho fica (a decupagem explica; o motor não usa).

Trecho só de áudio (pasta `audios`) aparece num fundo escuro: ponha uma cena de apoio nele.

## O que a decupagem registra

- `cortes`: o que saiu e por quê, `[{"arquivo": "gravacoes/camera.mp4", "inicio": 9.8, "fim": 14.1, "motivo": "tomada repetida"}]`. O motor não usa; a tela mostra.
- `verticais`: os cortes verticais filhos, quando o Wedson marca a opção (decisão Q41): `[{"id": "V01", "titulo": "...", "trechos": ["T02", "T03"]}]`, com os ids dos trechos deste roteiro.

## Exemplo

```json
{
  "titulo": "Minha viagem a Roma",
  "formato": "vertical",
  "musica": {"arquivo": "musicas/trilha.mp3", "volume": 0.12},
  "trechos": [
    {"id": "T01", "arquivo": "gravacoes/camera.mp4", "inicio": 3.2, "fim": 9.8, "motivo": "o gancho",
     "zoom": [{"em": 4.0, "dur": 1.2, "escala": 1.2}]},
    {"id": "T02", "arquivo": "gravacoes/camera.mp4", "inicio": 14.1, "fim": 22.5,
     "apoio": [{"arquivo": "fotos/coliseu.jpg", "em": 1.0, "dur": 3.0, "layout": "cima"}]},
    {"id": "T03", "arquivo": "fotos/coliseu.jpg", "dur": 2.5}
  ]
}
```
