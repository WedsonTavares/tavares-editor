# 31: Botão de like na tela

**O que construir:** pedido do Wedson em 08/11: "encaixar o pedido de like via transição ou botão no vídeo". A transição falada já está na skill `fabrica-videos-dark` (seção "Pedido de like") e no pedido do roteiro. Falta o botão de like animado na tela.

**Bloqueado por:** —

**Status:** ready-for-human (mapa e documentário prontos; falta conferir no pcprincipal com a voz de verdade)

- [x] Mapa: um ícone de polegar em `motores/mapa/assets/icones/`, no mesmo formato dos outros (game-icons.net, CC BY 3.0, como diz `LICENCA_game-icons.txt`, por exemplo o `thumb-up` do Delapouite). Assim o projeto pode usar `{"tipo": "icone", "icone": "thumb-up", ...}` com uma animação curta de entrada. Documentar em `motores/mapa/PROJETO.md`.
- [x] Documentário: um elemento de botão de like por cima da imagem, sincronizado com a frase do like.
- [x] Pedido do quadro-chave do mapa (`quadro-chave-mapa.md`): pôr o botão no instante da frase do like.
- [x] Pedido do quadro-chave do documentário (`quadro-chave-documentario.md`): depois que o botão existir lá.
- [x] Teste de fumaça do motor com o botão (`tests/motores/test_motor_mapa.py`: o quadro-chave com e sem o botão, e o vídeo `--teste` com os sons dele).

## Comments

- 08/11/2026, o mapa:
  - o ícone `thumb-up` (Delapouite, game-icons.net, CC BY 3.0, já na lista de `LICENCA_game-icons.txt`) em `motores/mapa/assets/icones/`;
  - um elemento próprio, `curtir`, em vez de só o ícone: uma pílula com o polegar e "CURTIR". Entra com um pop, leva um clique 0,55 s depois (afunda, volta e fica vermelha com o polegar claro, com o som de "tique") e sai. Dura 1,6 s, sem passar do fim da cena, e fica logo acima da legenda (acompanha o `y_legenda`). Os campos estão em `motores/mapa/PROJETO.md`;
  - o `servidor/projeto_mapa.py` aceita o tipo `curtir` (antes, o painel recusava tipo desconhecido antes do render). Um teste confere que o painel e o motor conhecem os mesmos tipos;
  - o pedido do quadro-chave do mapa manda pôr o `curtir` na cena da frase do like, com `em` na palavra como está no texto; sem frase do like no roteiro, sem botão. A skill (seção "Pedido de like", nas duas cópias) aponta para ele.
- 08/11/2026, revisão (padrões e spec), corrigida no mesmo dia:
  - o botão não passa do fim da cena (atravessaria a troca de câmera) e dura sempre o bastante para o clique aparecer;
  - respeita o `volume`; o lugar padrão acompanha a altura da legenda;
  - a pílula usa a mesma caixa com sombra dos rótulos (`caixa_com_sombra`), e o cache do adesivo passou a levar a borda;
  - saíram os campos que ninguém pediu (`x` solto e o tempo do clique);
  - o teste do motor passou a usar o lugar padrão, a palavra dita e o vídeo de teste.
- Falta (documentário): o motor do documentário monta pelo FFmpeg (imagens com movimento e a narração por seção). O botão precisa de um overlay no instante da frase do like, e esse instante vem da transcrição com o tempo de cada palavra (a da legenda). Depois, o pedido `quadro-chave-documentario.md` e a skill passam a citar o botão. Até lá, no documentário vale só a transição falada.
- 09/11/2026, o documentário:
  - no projeto.json, `"curtir": {"secao": "03", "em": "like"}`, com `em` a palavra do like como está na narração da seção (opcionais: `texto`, até 20 letras, e `cor`). O painel confere antes de baixar ou narrar: a seção existe e a palavra está nela (sem acento nem maiúscula, como o motor procura);
  - o motor acha o instante pela transcrição do VoiceStudio (o tempo de cada palavra, a mesma das legendas). Sem o VoiceStudio, estima pela posição da palavra no texto e avisa no log. O instante fica em `_montagem/curtir.json`, e a retomada não transcreve de novo;
  - o botão é o mesmo do mapa (pílula com o polegar e "CURTIR", pop, clique que deixa vermelho, 1,6 s), desenhado em PNGs pelo Pillow e colado só nas cenas que ele cruza. As outras cenas continuam no cache. Fica no canto de baixo à direita, acima da legenda, sem tapar o assunto. O pop e o tique entram na mixagem por cima da voz, sem mudar o volume dela;
  - o pedido do quadro-chave do documentário manda pôr o `curtir` na palavra do like (sem a frase no roteiro, sem botão); o pedido do ajuste manda manter a palavra ou atualizar o `curtir`; a skill (as duas cópias) aponta para o campo;
  - testes: o motor com e sem o botão (o quadro muda só no canto, antes da palavra nada, e o som do pop e do tique aparece) e a conferência do painel.
