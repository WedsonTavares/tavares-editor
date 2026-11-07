# Anotações da Fábrica de Vídeos

Atualizado em 07/11/2026. Contexto para qualquer conversa nova continuar de onde paramos.

## Decisões do Wedson

- Nada de programa que liga sozinho com o Windows. Em vez disso: um **painel local** que ele abre quando quer usar.
- Na etapa de edição, o Claude sempre entrega na conversa o "play" (qual .bat clicar) e os comandos do PowerShell para copiar.
- Os vídeos precisam sair com boa qualidade.
- Publicar no YouTube: sempre perguntar antes.
- Nicho 1: documentário e história bíblica. Sem canais de "fé em IA" e milagres. Vídeo 01 reprovado (07/11): o visual não ficou parecido com a referência.
- Nicho 2 (desde 07/11): Shorts de história, guerras, impérios e geopolítica, **em desenho ilustrado** (não infantil). Referência de estilo: canal History In Bold.
- Visual: um estilo só do começo ao fim, igual ao da referência. Misturar pinturas, fotos e gravuras foi o motivo da reprovação do vídeo 01.

## Nicho 2 — Shorts de história e geopolítica em desenho

Referência de estilo que o Wedson mandou: [History In Bold](https://www.youtube.com/watch?v=ya4wUOKv5Fc) (canal brasileiro, vídeos longos). Ilustração de quadrinho europeu com caricatura: personagens expressivos de nariz grande, traço com contorno, cenários pintados com luz quente de fim de tarde, metáforas visuais com humor (os aliados repartindo um bolo em Versalhes). Feito com IA de imagem, sempre no mesmo estilo.

Canais gringos novos de Shorts minerados em 07/11 (lista completa na aba "Shorts - História em desenho" da planilha):

| Canal | Criado | Views | Destaque | Estilo |
| --- | --- | --- | --- | --- |
| [Squire Explains](https://www.youtube.com/@SquireExplains/shorts) | 28/09 | 18,9 mi em 51 vídeos | 4,5 mi | Desenho 2D com cenário ilustrado, curiosidade de guerra em menos de 1 min |
| [Iffy Atlas](https://www.youtube.com/@iffyatlas/shorts) | 09/10 | 3,1 mi em 25 | 1 mi | Mapa com personagens em desenho, "e se" geopolítico |
| [WorldShift](https://www.youtube.com/@WorldShift-o3n/shorts) | 13/10 | 3,5 mi em 40 | 542 mil | Soldadinhos em desenho sobre mapas, guerras hipotéticas |
| [Map Extra](https://www.youtube.com/@MapExtraa/shorts) | 23/10 | 3,6 mi em 6 | 2,7 mi | Mapa ilustrado, Roma Antiga |
| [Backfire Toons](https://www.youtube.com/@BackfireToons/shorts) | 05/11 | 222 mil em 1 | 276 mil | Desenho 2D, história que parece mentira (acompanhar) |

Plano: modelar o formato do Squire Explains (pergunta curiosa, história com virada, 40 a 60 s) e as pautas de geopolítica do Iffy Atlas e do WorldShift, com o visual do History In Bold. Falta escolher o gerador de imagens com IA (sugestão: ComfyUI com FLUX rodando na placa NVIDIA, de graça).

Como a mineração foi feita: busca de Shorts no YouTube (filtro "este mês") com termos de história, guerra, impérios e geopolítica em inglês e espanhol, canal descoberto pelo Short, data de criação na página "Sobre" do canal, conferência visual das miniaturas. A busca com região EUA traz canais diferentes da busca com região Brasil: usar as duas.

## Canal 2 — Roma em Mapas (Shorts, desde 07/11)

- Modelo escolhido pelo Wedson: [Map Extra](https://www.youtube.com/@MapExtraa/shorts). Seis Shorts de 63 a 127 s sobre Roma resolvendo problemas; o maior (piratas) tem 2,7 mi de views em 8 dias.
- Pasta: `Canal 2 - Roma em Mapas/`. Motor próprio em `motor/mapa_shorts.py` (Pillow + FFmpeg): mapa antigo ilustrado, território romano, frotas animadas, zonas, setas, faixas, cartões com números, medalhão, legenda palavra por palavra em amarelo, efeitos sonoros, câmera que viaja e dá zoom. Cada Short é um `projeto.json` com cenas e elementos sincronizados pela palavra falada.
- Play: `GERAR_SHORT.bat` dentro da pasta do Short (narração, sincronização, vídeo). `PREVIA_RAPIDA.bat` para conferir em 540x960.
- Short 01 (piratas) pronto para gerar. Pautas 02 a 06 em `PAUTAS.md`.
- Roteiros passam pela skill humanizer (github.com/blader/humanizer): sem "não é X, é Y", sem travessão, sem frase de efeito no fim.

## Máquina de produção

- PC Windows "pcprincipal", placa NVIDIA, pasta `C:\Users\wedso\Desktop\Videos Dark Tavares`.
- Instalados: Python 3.12 (`%LOCALAPPDATA%\Programs\Python\Python312\python.exe`), FFmpeg 9.0.2 (winget), Pillow 13.
- VoiceStudio 0.5.7 com API local em `http://127.0.0.1:3900` e servidor MCP em `/mcp`. Voz "IA" (perfil `7de80535`) é a voz do Wedson.
- Também instalados: Adobe Premiere e CapCut.
- A GPU vai a 100% durante a narração: é normal, é o VoiceStudio usando a placa.

## Vídeo 01 — Missa de 7º dia

- Narração gerada em 07/11: 8 partes, 17 min 32 s no total, levou cerca de 4 minutos. Volume uniforme, sem cortes nem pausas longas.
- Montagem: primeira tentativa travou no download das imagens (Wikimedia limitou com erro 429). Script corrigido para baixar miniaturas em tamanho padrão, mais devagar. Rodando de novo desde 12:18.
- A voz "IA" fala cerca de 170 palavras por minuto: para vídeos de 20 a 30 minutos, escrever 3.500 a 5.000 palavras.
- Projeto do Premiere criado pelo Wedson em `Video 01 - Missa de 7 dia/concluido/`.

## Lições das imagens

- Baixar as imagens logo que o projeto do vídeo estiver pronto (`BAIXAR_IMAGENS.bat`), antes ou junto com a narração. As pausas do Wikimedia (de 15 a 120 s) passam enquanto a voz é gerada.
- Nunca baixar muitas imagens de uma vez em ritmo rápido: foi isso que provocou o bloqueio no vídeo 01.

## Lições do PowerShell

- Depois de colar comandos, apertar Enter: a última linha fica esperando.
- Não clicar dentro da janela durante a execução; se o título mostrar "Selecionar", apertar Esc.
- Ctrl+C para parar; rodar de novo continua de onde parou.

## Painel local (a fazer)

Uma página simples que roda no próprio PC (abre com um .bat, fecha quando fechar a janela). Sem login, sem nada rodando em segundo plano.

O que mostrar:

- Lista dos vídeos (uma pasta por vídeo) com o andamento de cada etapa: pesquisa do nicho, roteiro, narração (x de 8 partes), imagens (x de 60), montagem, capa, descrição, publicado.
- Status do VoiceStudio (motor pronto ou não) e da placa de vídeo.
- Log ao vivo da etapa que estiver rodando.

Botões:

- Gerar narração · Ouvir cada parte · Refazer uma parte.
- Baixar imagens · Ver as imagens de cada parte.
- Montar teste rápido (720p) · Montar vídeo final.
- Abrir pasta · Abrir no Premiere · Abrir no CapCut · Abrir o vídeo pronto.
- Copiar descrição · Copiar título · Ver capa.
- Etapas que dependem do Claude (pesquisa de nicho, roteiro, pautas): botão que copia o pedido pronto para colar na conversa.

## Short 01 — narração gerada (07/11, 14:05)

As 18 partes já foram geradas no VoiceStudio com a voz IA (histórico do app), total de 125 s. IDs no histórico, na ordem S01 a S18:
282bbaba, 1655dfdb, 425cbe41, 7c4fff3e, 87d69852, cd976b6c, e1952b89, d7c38eee, ed3fae21, 864b3ef5, 2b3f6d38, e05e39e5, 4d9b4d90, f4c37904, 36cf9704, 8a8e78e8, 726c135c, 616c056b.
O áudio de cada um sai em http://127.0.0.1:3900/audio/<id>.opus. Falta trazer para a pasta, renderizar e conferir.
