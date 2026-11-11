# 61: Atlas, as figurinhas e os personagens

**O que construir:** os personagens do GeoGlobeTales, adaptados para o Brasil (pedido do Wedson em 11/11: "personagens bem parecidos com o original, adaptados para a cultura daqui"). O que eles usam, visto quadro a quadro em três Shorts:

- A pessoa real recortada, com contorno branco de figurinha, sobre uma foto ou sobre o mapa, com o nome e uma seta desenhada à mão ("Karl Bushby").
- O retrato no hexágono ou no círculo, que entra grande e encolhe até virar um alfinete no mapa, e anda com a rota.
- O balão de fala que sai do retrato ("I'll return home only on foot").
- O objeto recortado em cima do país, para fazer piada: a pimenta "chili" deitada sobre o Chile, e uma mão que entra e tira a pimenta.
- O desenho com cara: Portugal com olhos, e uma mão de desenho animado que aponta.

De onde vêm as imagens (tudo grátis, testado em 11/11 no D:):

- **Foto real:** do Wikimedia Commons, com o nome e a licença conferidos como a foto de hoje, e recortada pelo BiRefNet (licença MIT).
- **Objeto ou desenho:** gerado na placa pelo FLUX.1 schnell (licença Apache 2.0, uso comercial liberado) e recortado pelo BiRefNet.

**Bloqueado por:** 59 e 60.

## 61a: no motor (com o PNG pronto na pasta do vídeo)

- [x] `figurinha`: o PNG recortado com contorno branco e sombra. Fica no mapa ou na tela, entra pulando ou deslizando, balança de leve, pode virar de lado. Pode ter `nome` com seta desenhada à mão e `fala` (o balão).
- [x] `retrato`: a foto no hexágono ou no círculo, com borda branca, presa ao mapa. Entra grande no meio da tela e encolhe até o lugar, pode andar por um `caminho` e pode ter `fala`.
- [x] Só no Atlas: validação, referência (PROJETO.md), pedido do Atlas e testes (`tests/motores/test_motor_figurinhas.py`, `tests/servidor/test_figurinhas_no_projeto.py`).

## 61b: no painel (de onde vêm as imagens)

- [x] O projeto pede a imagem de cada figurinha de um destes jeitos (feito na 61a, como na foto):
  - `"imagem"`: o nome do arquivo no Commons, para a foto real;
  - `"gerar"`: o pedido em inglês, para o desenho ou o objeto em 3D.
- [x] Antes de validar, o painel traz a foto do Commons (nome e licença conferidos) ou gera a imagem no ComfyUI, recorta no BiRefNet e grava em `figurinhas/` na pasta do vídeo (`servidor/figurinhas.py`, `servidor/comfyui.py`). Na revisão, a mesma imagem não é gerada de novo. A foto que não serve volta para a IA antes de ligar o ComfyUI.
- [x] O painel liga o ComfyUI só durante o quadro-chave e desliga no fim, porque ele ocupa 17 GB de memória. O caminho padrão é `D:\ComfyUI\ComfyUI_windows_portable`. Com menos de 20 GB de memória livre, ele nem liga: o FLUX caiu uma vez com 12 GB livres e levou outros programas junto. O problema da máquina (não instalado, sem memória, caiu) para a etapa com o aviso para o Wedson, em vez de voltar para a IA trocar a figurinha por ícone.
- [x] Os créditos das fotos vão para a descrição, como os das fotos de hoje.
- [x] Testes, com um ComfyUI de mentira (`tests/servidor/test_figurinhas_preparo.py`).
- [ ] Conferir com o ComfyUI de verdade depois de reiniciar o PC com a paginação nova (o teste de 11/11 caiu por falta de memória).
