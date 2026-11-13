# 83: o laço que encaixa

**O que construir:** pedido do Wedson em 13/11, depois da comparação das três versões do El Niño: "você analisou o final e o início dele pra ver se encaixa perfeitamente?". Depois: "quero que ajuste para que os próximos encaixem; não precisa mexer mais nesses, mas os próximos devem encaixar. Não mexa mais em nada, apenas nesse ajuste pros próximos".

**Status:** done (13/11)

**O que se viu na v3 do El Niño:**
- **O título piscava.** "EL NIÑO 2026" sumia nos últimos 0,3 s e voltava aos 0,5 s. O fim se funde no primeiro quadro, e o primeiro quadro ainda não tinha o título, que entrava na primeira palavra.
- **A música recomeçava do zero.** A faixa (cinemact-hereic-epic.mp3) abre com 0,45 s de silêncio e uma batida. O laço emendava o fim no começo da faixa: a música ia de −35,9 dB a −67,5 dB na emenda, e a batida de abertura tocava a cada volta.
- **Sem problema:** não houve estalo nem fala cortada, a pausa entre o "pergunta:" e o "El Niño" ficou em 0,6 s, e o globo estava na mesma posição.

**O que foi feito (vale para os Shorts em laço dos dois canais, do próximo vídeo em diante):**
- [x] **O título da abertura desde o primeiro quadro.** O título da S01 que entra até a primeira palavra já está na tela no primeiro quadro, sem entrar nem fazer som (`Video.titulo_da_abertura_na_tela`). A ponte traz o mesmo título, então ele fica parado na emenda.
- [x] **A música sem a entrada da faixa.** No laço, a música começa 1,5 s depois de a faixa começar a tocar (`inicio_da_musica`, pelo `silencedetect`; `ENTRADA_DA_MUSICA`). No fim, ela se funde no trecho que vem logo antes desse ponto, e a volta continua a mesma música.
- [x] **Conferido numa cópia do El Niño:** a música vai de −33,0 dB no fim a −34,4 dB no começo, sem buraco, e o título fica na tela do fim até a volta.
- [x] **O que não muda:** os vídeos já feitos, o vídeo longo e o Short sem laço. A pergunta continua uma só: o começo pergunta, e a ponte do fim ("E tudo volta à mesma pergunta:") faz a pergunta do começo virar também o fim.

Testes: `tests/motores/test_motor_laco.py` (o título no primeiro quadro, a música que pula o silêncio e a batida, e a faixa sem silêncio que começa no zero).
