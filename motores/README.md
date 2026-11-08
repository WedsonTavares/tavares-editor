# Motores de vídeo

Os motores que o painel chama para montar os vídeos. Cada um roda sozinho pela linha de comando e recebe a pasta do vídeo, onde fica o `projeto.json` (no motor de edição, o `roteiro-de-edicao.json` e a pasta `material/`). Nenhum deles escreve fora dessa pasta.

| Motor | Estilo | Formato | Comando |
| --- | --- | --- | --- |
| `mapa/mapa_shorts.py` | 1, mapa ilustrado (Short 01) | Vertical, 1080x1920 | `python motores/mapa/mapa_shorts.py "<pasta>" [opções]` |
| `documentario/montar_video.py` | 2, documentário com imagens do Wikimedia (Vídeo 01) | Longo, 1920x1080 | `python motores/documentario/montar_video.py "<pasta>" [opções]` |
| `edicao/editar_material.py` | o meu material (tarefa 21): cortes, legenda, rosto, zoom, apoio e música | Vertical ou Longo | `python motores/edicao/editar_material.py "<pasta>" [opções]` |

Rode qualquer um deles com `--help` para ver todas as opções.

## Opções que todos têm

- `--teste`: roda sem VoiceStudio e codifica pela CPU. A narração é muda, com o tempo estimado pelas palavras. No documentário, as imagens são desenhadas na hora, sem internet. Tudo o que o teste gera fica na subpasta `_teste/` da pasta do vídeo, e os arquivos de verdade (vídeo, capa, descrição, narração, imagens) não são tocados.
- `--rapido`: prévia leve (mapa em 540x960 a 15 qps, documentário em 1280x720 a 24 qps).
- `--cpu`: codifica pela CPU mesmo com placa NVIDIA.
- `--progresso-json`: além do log de sempre, imprime eventos para o painel (ver abaixo).

## Quadro-chave

- Mapa: `--quadros 0.5,50%,fim` desenha só esses instantes em `quadro-chave/quadro_NN_TTT.Ts.png`, em 1080x1920. Aceita segundos, porcentagem da duração ou `fim`. Não usa o VoiceStudio: sem narração gravada, usa o tempo estimado pela fala.
- Documentário: `--quadro-chave` baixa as imagens e gera `quadro-chave/capa.jpg` (1280x720) e `quadro-chave/grade.jpg`, com todas as imagens escolhidas e a parte de cada uma. Imagem que ainda não baixou aparece como um quadro vazio marcado "não baixou", e o evento `pronto` traz a lista em `faltando`.

## Eventos de progresso (`--progresso-json`)

Cada evento é uma linha que começa com `@@ `, seguida de um objeto JSON. As linhas sem esse começo são o log de sempre, para gente ler.

```
@@ {"fase": "quadros", "feito": 120, "total": 3600, "falta_s": 340}
@@ {"fase": "pronto", "arquivo": "C:\\...\\Short01_Piratas.mp4", "duracao": 125.4}
@@ {"fase": "erro", "mensagem": "O VoiceStudio não está respondendo..."}
```

- Campos: `fase` (sempre presente), `feito` e `total` (quando dá para contar), `mensagem` e `arquivo`, quando fizer sentido. O primeiro evento de `quadros` (mapa) ou `cenas` (documentário) já conta o que estava pronto de uma execução anterior e traz `retomado: true`.
- Fases do mapa: `narracao`, `sincronizacao`, `quadros`, `audio`, `codificacao`, `aviso`, `pronto`, `erro`.
- Fases do documentário: `imagens`, `narracao`, `cenas`, `mixagem`, `legendas`, `aviso`, `pronto`, `erro`.
- O último evento de uma execução é sempre `pronto` ou `erro`, inclusive em erro inesperado. Com erro, o código de saída é diferente de zero.

## Continuar de onde parou

Os motores pulam o que já está feito: narrações em `audio/`, imagens em `imagens/`, quadros em `_render/` (mapa) e cenas em `_montagem/` (documentário). Uma montagem interrompida continua quando o motor roda de novo. O mapa apaga os quadros JPEG depois de codificar o vídeo final, para liberar espaço (uns 2 GB), a não ser com `--manter-quadros`.

## Testes

`.venv/bin/pytest -m lento tests/motores` roda cada motor em modo de teste num projeto mínimo. Sem FFmpeg no sistema, os testes usam o do pacote `imageio-ffmpeg`.

## Motor de edição (o meu material)

- Lê `roteiro-de-edicao.json` (formato em `edicao/ROTEIRO.md`, conferido por `servidor/roteiro_de_edicao.py`) e os arquivos de `material/`.
- `--teste` cria material sintético em `_teste/` (uma gravação com tom, uma foto e uma música, com a transcrição) e monta pela CPU; `--formato longo` testa o Longo.
- `--quadros 1,50%,fim` desenha só esses instantes em `quadro-chave/`.
- Cada trecho montado fica em `_montagem/edicao/`, com uma assinatura no nome: rodar de novo aproveita os que não mudaram.
- No Vertical, a gravação deitada é cortada numa janela 9:16 que segue o rosto (OpenCV); sem rosto, ou sem o OpenCV, fica no centro.
- A legenda usa a `Montserrat-Black.ttf` do mapa. O nome de família vem de dentro do arquivo (ele se chama "Montserrat Thin" por dentro, mas desenha a letra Black).
- Sai também `timeline_premiere.xml`, que aponta para os arquivos originais do material, com os cortes.
- Fases do `--progresso-json`: `trechos`, `juntando`, `quadros`, `aviso`, `pronto`, `erro`.
