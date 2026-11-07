# Canal 2 — Roma em Mapas (Shorts)

Shorts de história contados em mapa ilustrado, modelados do canal [Map Extra](https://www.youtube.com/@MapExtraa/shorts) e adaptados para o Brasil. Cada Short tem uma pasta própria com o projeto.json (roteiro, cenas e animações). O motor que desenha tudo fica em `motor/`.

## Como gerar um Short

1. Abra o VoiceStudio e espere aparecer "Motor pronto".
2. (Opcional) Coloque uma música na pasta `musica/` do Short.
3. Dê dois cliques em `GERAR_SHORT.bat` dentro da pasta do Short. Ele:
   - gera a narração de cada cena com a sua voz;
   - sincroniza as palavras (legenda e animações entram na hora certa);
   - desenha o vídeo em 1080x1920, 30 quadros por segundo, usando todos os núcleos do processador;
   - mistura voz, efeitos sonoros e música, e codifica com a placa NVIDIA.
4. O vídeo sai na pasta do Short (por exemplo `Short01_Piratas.mp4`), junto com `legendas.srt`.

`PREVIA_RAPIDA.bat` faz uma versão leve (540x960) para conferir antes do vídeo final.

Se parar no meio, rode de novo: a narração já gerada fica salva e não é refeita.

## O que tem aqui

| Item | Para que serve |
| --- | --- |
| `motor/mapa_shorts.py` | O motor de animação |
| `motor/assets/` | Mapa base ilustrado, território romano, zonas, ícones, navios e efeitos sonoros |
| `motor/fontes/` | Fontes Cinzel e Montserrat (licença OFL) |
| `Short 01 - Piratas/` | Primeiro Short, pronto para gerar |
| `PAUTAS.md` | Os próximos 5 Shorts, com os fatos de cada um |
| `CREDITOS.md` | Licenças do mapa, ícones e fontes |

## Se der erro

| Mensagem | O que fazer |
| --- | --- |
| O VoiceStudio não está respondendo | Abra o VoiceStudio e espere aparecer "Motor pronto" |
| FFmpeg não encontrado | Rode o `INSTALAR_PROGRAMAS.bat` da pasta do Vídeo 01 |
| Falta a narração audio/S03.wav | Rode o `GERAR_SHORT.bat` de novo com o VoiceStudio aberto |
| aviso: palavra "x" não achada | Não é erro: a animação usa o início da cena |
