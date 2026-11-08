# 31: Botão de like na tela

**O que construir:** pedido do Wedson em 08/11: "encaixar o pedido de like via transição ou botão no vídeo". A transição falada já está na skill `fabrica-videos-dark` (seção "Pedido de like") e no pedido do roteiro. Falta o botão de like animado na tela.

**Bloqueado por:** —

**Status:** ready-for-agent (o mapa ficou pronto em 08/11; falta o documentário)

- [x] Mapa: um ícone de polegar em `motores/mapa/assets/icones/`, no mesmo formato dos outros (game-icons.net, CC BY 3.0, como diz `LICENCA_game-icons.txt`, por exemplo o `thumb-up` do Delapouite). Assim o projeto pode usar `{"tipo": "icone", "icone": "thumb-up", ...}` com uma animação curta de entrada. Documentar em `motores/mapa/PROJETO.md`.
- [ ] Documentário: um elemento de botão de like por cima da imagem, sincronizado com a frase do like.
- [x] Pedido do quadro-chave do mapa (`quadro-chave-mapa.md`): pôr o botão no instante da frase do like.
- [ ] Pedido do quadro-chave do documentário (`quadro-chave-documentario.md`): depois que o botão existir lá.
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
