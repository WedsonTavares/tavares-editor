---
name: "fabrica-videos-dark"
description: "Use quando o Wedson pedir para minerar nichos, criar, montar ou editar vídeos da Fábrica de Vídeos Dark (canais gringos adaptados para o Brasil) ou mexer no painel Tavares Editor."
---

# Fábrica de Vídeos Dark

## Quando duas regras divergem

As regras vêm de vários lugares, e a mais nova do Wedson é a que vale. Na dúvida, nesta ordem:

1. O pedido da etapa (o texto que o painel manda agora).
2. As regras que o Wedson aprovou na Conversa (`regras-aprovadas.md`, nesta pasta).
3. Esta skill da Fábrica.
4. A skill do canal (nasce do estudo do canal modelo e pode ter ficado velha) e o CONTEXTO.md do canal (é um diário: a anotação mais nova vale sobre a mais antiga). Cada vídeo começa do zero (pedido do Wedson em 10/11): as etapas de um vídeo recebem só a skill do canal e as regras aprovadas, sem o diário do canal nem o roteiro de outro vídeo.
5. A referência do motor (`motores/mapa/PROJETO.md`) manda no que o motor sabe desenhar.

Se a skill do canal disser uma coisa e esta skill outra (o tamanho do Short, o pedido de like, o molde do título, as fotos), siga esta skill e anote a diferença no CONTEXTO.md, para o Wedson atualizar a do canal.

## Dentro do painel Tavares Editor (o que vale nas etapas)

Quando você roda numa etapa do painel (o pedido diz "Você está na pasta de um vídeo do painel Tavares Editor"), vale isto, junto com todas as regras desta skill:

- O pedido da etapa manda nas pastas e nos arquivos: trabalhe na pasta do vídeo (ou do canal). O CONTEXTO.md dessa pasta faz o papel do ANOTACOES.md: leia antes e escreva nele ao terminar. O ANOTACOES.md e a pasta principal ficam para a produção manual.
- Quem roda narração, motores e montagem é o painel, pela fila. Não entregue .bat nem comandos de PowerShell: as seções marcadas "fora do painel" são da produção manual.
- A voz é a que o Wedson confirma na etapa 8; o painel preenche a voz no projeto.
- Perguntas: siga o jeito que o pedido da etapa explica (perguntas.json, uma rodada, com recomendação). "Trabalhar sem ficar perguntando" vale para o resto.

## Qualidade do vídeo (pedido do Wedson em 09/11)

"No fim o sistema deve cuspir um vídeo de boa qualidade, sincronizado, com as transições corretas, desenhos e coisas que façam sentido." Nenhuma regra desta skill sai por causa disso; elas se somam:

- Desenho que faz sentido: cada cena mostra o assunto da fala (o lugar, a coisa, o número). Depois do gancho, a explicação aparece desenhada e animada, nunca só em texto (pedido do Wedson em 10/11): o funcionamento de uma obra ou de um sistema vai num esquema. No mapa, o lugar pequeno (lago, túnel, ponte, vale) vai numa lupa; o problema de relevo, num corte; lago, pântano e campo em área; túnel, canal, aqueduto e rota em linha. Ícone genérico só quando nada disso serve.
- Recurso que falta pode vir da internet (pedido do Wedson em 09/11): ícone do game-icons.net ("autor/nome", o painel baixa), coordenadas de um contorno para área e linha, fatos e datas para conferir, e a foto do Wikimedia Commons (licença livre) no painel `foto`, até 3 por vídeo: em cor, atual e mostrando exatamente o fato que a fala conta naquele momento (o lugar, a obra, a peça, a reconstrução), nunca uma foto velha só para enfeitar. Imagem de outro estilo não entra no lugar do mapa.
- Um painel por vez, cada um saindo quando o assunto muda; nada cobre a legenda nem sai da tela.
- Visual do mapa (tarefa 53): pergaminho (o ilustrado, Europa e Mediterrâneo) ou satélite (a Terra da NASA, o mundo inteiro, com fronteiras finas), escolhido no canal. O satélite é moderno do começo ao fim: o globo no espaço na abertura, o mapa de satélite, o `destaque` do país ou estado de que a fala trata e as fotos em cor. O Atlas (tarefa 59, do canal Lupa no Mapa) é o satélite com os países pintados, como o GeoGlobeTales: o `pintar` só vale nele.
- Cenário com variedade (pedido do Wedson em 10/11): a luz da cena segue o clima da história (noite, fogo, ouro, frio, antigo, tempestade, guerra, de 2 a 4 por vídeo), o ambiente (brasas, chuva, neve, poeira, fumaça) e o impacto marcam as cenas fortes, e a foto mostra o rosto ou o objeto real. O mapa continua o centro; a cena seguinte nunca repete a anterior.
- Sincronia: cada elemento entra na palavra que fala dele.
- Roteiro em trechos (pedido do Wedson em 12/11: "cada trecho deve ser pensado, tanto na ordem quanto na sincronia"): cada linha do roteiro vira uma cena. Na ordem, ela nasce da anterior e prepara a seguinte; na sincronia, diz uma coisa que dá para mostrar naquele instante. Linha sem nada para mostrar deixa a tela parada.
- Transições: a câmera viaja quando o lugar muda e fica parada quando não muda.
- Duração do Short (pedidos do Wedson em 10/11 e 11/11): no máximo 1 minuto, ou seja, até 150 palavras de fala. O canal pode escolher 1 minuto e meio no painel (até 225 palavras), e o pedido do roteiro diz o limite do canal: vale o do pedido. O painel pede um corte ao Claude quando passa. Os modelos gringos (de 63 a 127 s) dão a história; o nosso conta a mesma no tempo do canal.
- Abertura: o título é uma pergunta, e a primeira fala é ele, palavra por palavra, com o mesmo gancho na tela já na primeira palavra, junto do lugar. A segunda fala dá a tensão, antes de qualquer contexto. A pergunta não entrega a resposta (12/11).
- Fechamento: o fecho responde à pergunta do começo (a amarração), com o número ou a imagem final da história. Um fato solto no fim não fecha nada. No Short, o vídeo termina em laço (pedido do Wedson em 12/11: "que o final encaixe com o começo, que pareça que acabou, mas reiniciou e a pessoa nem percebeu"): depois do fecho, a última fala é a ponte, uma frase curta que devolve a pergunta e termina em dois-pontos, e a primeira fala, o título, a completa ("E tudo volta à mesma pergunta:" e, do começo, "El Niño 2026: o que acontece se o vento do Pacífico parar?"). Na tela, a última cena volta à câmera e ao título da primeira; o motor funde os últimos instantes no primeiro quadro e emenda a música.
- Embalagem (pedido do Wedson em 10/11: "o título e a foto são a embalagem, têm que ser chamativos"): decidida antes do roteiro, com a pesquisa de palavras-chave. A palavra-chave é o nome exato que as pessoas buscam (o lugar, a obra, a pessoa: "Panteão", e não "Roma"); o título é extremamente impactante e verdadeiro, com a palavra-chave nas primeiras palavras e em forma de pergunta que só o vídeo responde (o número que surpreende e o contraste entram dentro dela), até 60 caracteres. Para não repetir os títulos recentes do canal, varia o começo da pergunta (Como, Por que, Quem, O que, Qual), e não a forma (12/11: 6 dos 7 títulos do modelo do Roma são pergunta, e o título afirmativo do Karl segurou 52,5%). A primeira fala diz a palavra-chave nas primeiras oito palavras (os três primeiros segundos). O pacote usa o título como está, porque ele é a primeira fala, e traz 2 alternativos e termina a descrição com três hashtags do assunto. As capas são três alternativas (o número, a pergunta, o conflito), de 2 a 4 palavras em caixa alta que completam o título sem repetir, com a palavra mais forte em amarelo, sobre a cena mais forte sem legenda. Antes do roteiro, o painel pesquisa o que as pessoas digitam no YouTube sobre o assunto (o pacote reaproveita a mesma pesquisa); palavras-chave, tags e a primeira frase da descrição saem dela, e o nome do canal entra na descrição e nas tags. O comentário fixado traz a pergunta da linha "Comentário fixado" da Embalagem do roteiro (no vídeo longo, a mesma pergunta do fim).
- Depois de montar o projeto, o painel desenha todas as cenas em folhas e mede o que estraga o vídeo; confira as folhas e corrija antes da aprovação.
- A voz: o perfil do VoiceStudio precisa ter o texto da amostra igual ao que a amostra fala, palavra por palavra. A palavra a mais vira fala a mais no começo de cada parte (tarefa 30).

## Onde fica tudo

- PC de produção: Windows "pcprincipal", RTX 4070 Ti SUPER. Pasta principal: `C:\Users\wedso\Desktop\Videos Dark Tavares`.
- O painel instalado fica em `C:\Users\wedso\Desktop\Tavares Editor` (não se mexe nele: muda pelo botão Atualizar) e o código para desenvolver em `C:\Users\wedso\Desktop\Códigos Wedson Tavares\tavares-editor`. O histórico completo está no `HANDOFF.md` do painel.
- Antes de começar, ler `ANOTACOES.md` na pasta principal: lá estão as decisões, o estado de cada vídeo e o plano do painel local.
- Planilha de canais: `Canais - Documentário e História Bíblica.xlsx`. Status possíveis: A analisar, Iniciado, Modelar, Em teste, Descartado.
- Documentos de referência: "Fábrica de Nichos — Passo a Passo" e "Canal 1 — A Bíblia e as tradições brasileiras" (cópias .md na pasta principal).
- Programas no PC: Python 3.12 (`%LOCALAPPDATA%\Programs\Python\Python312\python.exe`), FFmpeg (winget), Pillow, VoiceStudio, Adobe Premiere e CapCut.
- Projeto do Premiere de cada vídeo: `Video NN - .../concluido/`.

## Regras gerais

- Trabalhar sem ficar perguntando: decidir pelo que está aqui e dizer no final o que foi decidido.
- Sempre perguntar antes de: publicar ou enviar algo ao YouTube, gastar dinheiro, apagar arquivos ou fazer algo sem volta.
- Não instalar agentes, serviços ou programas que rodem sozinhos ou liguem com o Windows. O caminho combinado é o painel local que o Wedson abre quando quer (ver `ANOTACOES.md`).
- Qualidade acima de velocidade: 1080p, codificação NVIDIA na qualidade alta, imagens de boa resolução.
- Sempre atualizar `ANOTACOES.md` ao fim de cada etapa importante.
- As regras que o Wedson aprova pela Conversa do painel ficam em `regras-aprovadas.md`, nesta pasta (fora do Git). Se o arquivo existir, leia e siga as regras dele junto com estas.

## Mineração de nichos

- Procurar canais gringos (inglês, espanhol, alemão, francês) novos: a pesquisa de nichos do painel olha os últimos 12 dias (até 15) (tarefa 42).
- Validar pela velocidade: quente com 10 mil views por dia ou um vídeo de 100 mil; aquecido com 2 mil por dia ou um vídeo de 20 mil. Vários canais novos no mesmo assunto são o sinal mais forte de nicho quente.
- Só temas universais que dá para adaptar à cultura brasileira. Conferir se o título traduzido já existe no YouTube Brasil.
- Nichos do Wedson: documentário e história bíblica (Canal 1) e Shorts de história, guerras, impérios e geopolítica em mapa ilustrado (Canal 2). Não usar canais de "fé em IA" ou milagres.
- Visual: o fundo e o estilo principal são um só do começo ao fim, igual à referência escolhida (misturar pinturas, fotos e gravuras como fundo reprovou o Vídeo 01). No mapa, a foto entra só no painel `foto`, em cor e mostrando o fato da fala.
- Evitar: compilação de clipes de terceiros, rosto ou voz de famosos, personagens com dono.
- Registrar cada canal achado na planilha.

## Canal 1 — A Bíblia e as tradições brasileiras

- Canal modelo: Detrás de las Escrituras (México).
- Ângulo: a Bíblia comparada às tradições brasileiras (missa de 7º dia, vela para os mortos, benzedeira, simpatia, Cosme e Damião, sete ondas etc.). Não traduzir títulos do canal modelo.
- Público: católicos e evangélicos de 45+. Tom respeitoso, mostrando os dois lados. Outras religiões são explicadas, nunca atacadas.
- Vídeo longo de 20 a 30 minutos. Título no molde "pergunta + resposta prometida". Capa: pintura + 2 a 4 palavras em caixa alta.
- Roteiro: cena do dia a dia com a pergunta → de onde veio a crença → versículo lido palavra por palavra → as leituras sérias → ligação com Jesus → resposta final e pergunta para os comentários.
- A voz "IA" fala cerca de 170 palavras por minuto: 3.000 palavras dão uns 17,5 minutos. Para 20 a 30 minutos, escrever 3.500 a 5.000 palavras.
- No máximo 4.000 caracteres por parte do roteiro (limite da API do VoiceStudio). Dividir em 8 a 12 partes. Números e referências bíblicas por extenso.
- Conferir fatos históricos em fonte antes de escrever.

## Canal 2 — Roma em Mapas (Shorts)

- Modelo: Map Extra (youtube.com/@MapExtraa), 6 Shorts de 63 a 127 s sobre Roma resolvendo problemas; o de piratas fez 2,7 mi em 8 dias.
- Estrutura do roteiro: pergunta no título → problema em números → solução em passos com nome ("primeiro passo") → resultado → número final que surpreende. Adaptar com referência brasileira ("quase a largura do Brasil").
- Motor próprio: `motores/mapa/mapa_shorts.py` no painel. Cada Short é um `projeto.json` com cenas (texto da legenda, `fala` com números por extenso, câmera [lon, lat, zoom]) e elementos sincronizados pela palavra falada (`"em": ":fome+0.3"`). Os elementos, as luzes, os ambientes e os visuais (pergaminho, satélite e Atlas) estão na referência do motor, `motores/mapa/PROJETO.md`, que é a que vale.
- Rodar: `python mapa_shorts.py "<pasta do short>"` (narração + sincronização + vídeo 1080x1920 a 30 qps), `--rapido` para prévia 540x960, `--teste` sem VoiceStudio.
- Roteiros passam pela skill humanizer antes de gravar.

## VoiceStudio (API local, http://127.0.0.1:3900)

- `POST /generate` (multipart: text, language=pt, profile_id=7de80535) devolve WAV 24 kHz e cria item no histórico do app.
- `GET /history?limit=N` lista os itens; `GET /audio/<id>.opus` devolve o áudio em Opus (~70 kbps).
- `POST /v1/audio/speech` (JSON, compatível com OpenAI; input até 4096 caracteres) e `POST /v1/audio/transcriptions` (multipart, verbose_json, timestamp_granularities[]=word) para tempo de cada palavra.
- O app salva as saídas em `%APPDATA%\OmniVoice\outputs`. `/export/record` só registra, não copia o arquivo.

## Mineração (método que funcionou; fora do painel)

- API interna do YouTube (innertube) chamada de dentro do navegador: `/youtubei/v1/search` com params `EgQIBBAJ` (Shorts deste mês) e `EgIQCQ==` (Shorts), `/youtubei/v1/browse` com params `EgVhYm91dPIGBAoCEgA=` (sobre: data de criação, inscritos, país) e `EgZzaG9ydHPyBgUKA5oBAA==` (aba Shorts), `/oembed` para achar o canal de um Short.
- Buscar com região EUA e Brasil: trazem canais diferentes. Excesso de chamadas ao `player` dispara o bloqueio "confirme que não é um robô".
- Para o painel, o plano é usar a YouTube Data API v3 (chave gratuita) com yt-dlp de reserva.

## Pedido de like, inscrição e comentário (regras do Wedson, 08/11 a 10/11; o Short mudou em 12/11)

- **No Short (vertical), desde 12/11:** a fala não pede nada. O vídeo termina no fecho da história e na ponte do laço (ver Fechamento), sem pergunta para quem assiste, like, inscrição ou "comenta aí". O porquê, nos números dos nossos canais: os Shorts do Roma em Mapas que terminavam na história seguraram 64 a 70% das pessoas ("visto x deslizado") e tiveram de 4,7% a 9,7% de curtidas; o do Lupa no Mapa que pedia o like no fim segurou 52,5% e teve 2,8%. O Short que termina na história emenda de novo no começo.
    - A pergunta para os comentários continua existindo, mas fora da fala: no roteiro, na linha "Comentário fixado" da Embalagem; no pacote, no comentário fixado, que você fixa ao publicar.
    - No meio do vídeo, o botão na tela, **sem fala, com o som do botão** (desde 12/11, pedido do Wedson: o pop na entrada e, no clique, o clique com o ding, no CURTIR e no INSCREVA-SE): logo depois do primeiro momento de valor (a virada ou o número que surpreende), o CURTIR animado (polegar) e o INSCREVA-SE vermelho, que leva um clique e vira INSCRITO, como no YouTube (uns 2,4 segundos), sem tapar o assunto principal. A história não para. No fim, nenhum botão.
- **No vídeo longo (horizontal):** o pedido **falado** de like e inscrição fica no **fim**, junto da pergunta do fim (atualizado em 10/11: o pedido falado no meio fazia as pessoas saírem do vídeo). Uma frase curta, de até 14 palavras, que pede o like e a inscrição juntos. Por exemplo: "E você, teria cruzado essa ponte? Conta aqui, e deixa o like e se inscreve." No meio, o mesmo botão em silêncio.
    - Nunca no primeiro minuto (é o gancho).
- Como fazer o botão:
    - No mapa, é o elemento `curtir` do motor (ver `Tavares Editor/motores/mapa/PROJETO.md`): o do meio sem fala e com o som dele (sem `"som": false`), numa palavra logo depois do primeiro momento de valor. O INSCREVA-SE vem junto; `"inscrever": false` deixa só o CURTIR.
    - No documentário, é o campo `curtir` do projeto.json (`{"secao": "03", "em": "palavra", "som": false}`), no meio do vídeo, com `em` uma palavra da narração da seção logo depois do primeiro momento de valor. O motor põe o botão no instante da palavra, no canto de baixo à direita, acima da legenda, com o INSCREVA-SE embaixo.
- A pergunta para os comentários: ligada à história e fácil de responder numa palavra ou numa escolha. Por exemplo: "Você teria cruzado essa ponte?" ou "Qual dos três você escolheria?". Nada de "comenta aí embaixo" sem pergunta, nem pergunta genérica ("o que você achou?"): a pergunta nasce do assunto do vídeo.
- Passa pelo humanizer como o resto: soa como quem conta a história, não como anúncio.

## Painel Tavares Editor

- Ver `Tavares Editor/HANDOFF.md` e `Tavares Editor/docs/perguntas-rodada-1.md`. Seguir o fluxo do mattpocock/skills: grilling → to-spec → to-tickets → implement com tdd → code-review.

## Produção de cada vídeo (fora do painel)

- Criar a pasta nova copiando a estrutura da pasta do vídeo anterior, sempre com o `montar_video.py` mais novo: `.bat`, `projeto.json`, `narracao/`, `audio/`, `musica/`, `roteiro.md`, `LEIA-ME.md`.
- Voz: VoiceStudio, perfil "IA" (`7de80535`, é a voz do Wedson), modelo omnivoice, idioma pt, num_step 32. O script gera a narração pela API local em http://127.0.0.1:3900; o VoiceStudio precisa estar aberto com "Motor pronto". A narração de 17 minutos levou uns 4 minutos para gerar.
- Imagens: Wikimedia Commons, só domínio público, CC0, CC BY ou CC BY-SA. Cerca de 8 por parte, com o título exato do arquivo no `projeto.json`.
    - O Wikimedia limita downloads (erro 429). O script baixa miniaturas em tamanho padrão (1920, 1280 ou 960 px), espera 1,5 s entre arquivos e respeita o pedido de pausa do servidor. Não voltar a baixar o arquivo original em massa.
    - Se uma parte ficar com menos de 3 imagens, o script para e avisa; basta rodar de novo depois de uns minutos.
- Música: arquivo na pasta `musica/` do vídeo.

## Etapa de edição e montagem (regra do Wedson; fora do painel)

Quando chegar na edição ou montagem, não tentar rodar sozinho. Sempre colocar na conversa:

1. O "play": qual arquivo `.bat` clicar duas vezes, e em que ordem (`INSTALAR_PROGRAMAS.bat` só na primeira vez; depois `GERAR_NARRACAO.bat` e `MONTAR_VIDEO.bat`).
2. Os comandos equivalentes para o PowerShell, num bloco de código pronto para copiar, sempre começando por:
    ```powershell
    $py = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
    cd "C:\Users\wedso\Desktop\Videos Dark Tavares\Video NN - Tema"
    ```
3. Os avisos do PowerShell:
    - depois de colar, apertar Enter (a última linha colada fica esperando o Enter);
    - não clicar dentro da janela enquanto roda; se o título mostrar "Selecionar", apertar Esc para continuar;
    - para parar, Ctrl+C; rodar de novo continua de onde parou.
4. O que vai sair e onde: o vídeo `.mp4`, `capa.jpg`, `descricao_final.txt` e `timeline_premiere.xml`, todos na pasta do vídeo.
5. Como abrir no Premiere: abrir o projeto em `concluido/` e ir em Arquivo > Importar > `timeline_premiere.xml`.

## Acompanhar e conferir (fora do painel)

- Enquanto roda: contar arquivos em `audio/`, `imagens/` e `_montagem/` pelo terminal do Claude no PC, e olhar a janela do PowerShell por captura de tela (acesso só para ver, sem digitar).
- Se parecer parado: ver na tela se há erro, pausa do Wikimedia, modo "Selecionar" ou comando esperando Enter, e avisar o Wedson na hora.
- Depois de pronto: conferir duração, capítulos, `descricao_final.txt`, volume do áudio e alguns quadros do vídeo antes de liberar para publicar.