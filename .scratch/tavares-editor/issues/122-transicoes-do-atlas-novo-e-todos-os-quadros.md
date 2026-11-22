# 122: as transições do Atlas novo e todos os quadros na aba Quadro-chave

**O que construir:** no Atlas 2.0 (Lupa no Mapa e Roma em Mapas), a câmera afasta e chega com calma em toda troca de lugar: a viagem longa vai pelo globo quando o lugar dá tempo, e nenhuma viagem longa vira um pulo colado no mapa. Junto, o pacote do vídeo 17 que estava parado. E, na aba Quadro-chave do Monitor, todos os quadros da revisão (cena e segundo), com os que a conferência acusou marcados e o texto do problema.

Pedido do Wedson (21/11), sobre o vídeo 20 do Lupa no Mapa (a Pangeia): "o globo não tá afastando, tá ficando muito colado. Você não tinha corrigido isso aí? [...] uma hora dá certo, outra hora não dá"; "pode fazer [...] meta todos esses ajustes aí"; "quando eu vou ver os quadros, ele só me mostra 3 quadros. Eu quero que me mostre todos os quadros [...] e os que tiver estranho, que ele recomendar ali que tá com erro, ele marca qual que é"; "muito cuidado, não mexa no que não precisa".

**Status:** feito; falta o Wedson refazer o vídeo 20 e conferir

## Por quê (o vídeo 20, medido no plano de câmera do motor)

- **0:18,8, S04 → S05 (Brasil → África, 48°):** pedia globo, mas "Ele não cruzaria um oceano." dura 1,98 s e o motor exigia mais de 2 s só daquela cena. Sem o globo, o voo plano herdava o "afasta 0" do plano do globo: o Atlântico atravessado em 1,45 s, colado no mapa.
- **0:31, 0:53, 1:15 (S10, S15, S19), 26° a 40°:** viagens espremidas em 0,7 a 1,2 s, quase sem afastar. A trava da tarefa 88 (a câmera parada enquanto a informação entra) contava o painel do ano, o título e o carimbo, que ficam na tela e não precisam da câmera parada; com a data na primeira palavra ("Há uns 130", "Em 1912"), sobrava meio segundo, e a viagem caía no mínimo de 0,7 s, qualquer que fosse a distância.
- **1:04, S17 (Groenlândia, 84°):** o globo foi, mas espremido no mínimo de 1,5 s.
- Desde a tarefa 121 cada frase é uma cena (1,7 a 9 s), e a câmera troca de lugar em cenas curtas muito mais vezes: por isso piorou nos vídeos novos e varia de um vídeo para outro. A correção do vídeo 17 (o globo pelo lugar inteiro) ficou parada e nunca chegou ao painel.

## O que não muda (a trava)

- Fora do Atlas 2.0 (pergaminho, satélite, Atlas antigo), o motor desenha igual. Documentário, Material dinâmico (GTA, Gamer Diny) e o vídeo longo em takes ficam como estão.
- A aba Quadro-chave continua mostrando os 3 quadros de sempre; os quadros da revisão entram embaixo. Nos vídeos de antes, aparecem as folhas da revisão que já existem.

## Tarefas

- [x] **122a.** O globo conta o lugar inteiro (a cena e as seguintes no mesmo lugar), não só a frase (o pacote do vídeo 17).
- [x] **122b.** Sem o globo, o voo plano afasta conforme a distância, nunca 0. E a causa mais funda: o mínimo de zoom 0,95 (tarefa 93) cortava o afastamento no meio do voo; agora o voo afasta até no máximo a Terra inteira (`zoom_da_terra`), e nas pontas nada muda.
- [x] **122c.** Na trava da tarefa 88, só o que é preso ao mapa segura a câmera (o painel do ano, o título, o carimbo, o contador e os demais presos na tela entram com ela andando); a viagem longa tem um mínimo pela distância (`minimo_da_viagem`), e o globo, 2 s.
- [x] **122d.** A revisão acusa a viagem longa que ainda anda quando a informação do mapa entra (`viagem_andando`). A de longe que foi pelo mapa plano por falta de tempo ficou de fora: com o afastamento de verdade, ela já abre até a Terra.
- [x] **122e.** O pacote do vídeo 17: o contador chega ao número quando a voz fala; as pausas de data e de pergunta mais curtas; no molde, o que entra sai (16), a troca de continente vai pelo globo (17) e a regra 18: na troca de lugar, o desenho do mapa entra da terceira ou quarta palavra em diante.
- [x] **122f.** A revisão guarda cada quadro solto (cena, segundo, marcado), e a rota entrega os quadros com os problemas de cada um.
- [x] **122g.** A aba Quadro-chave mostra todos os quadros, com os marcados em vermelho e o texto do problema; nos vídeos de antes, as folhas.
- [x] **122i.** "Corrigir as cenas marcadas" (pedido do Wedson: "refaço apenas ele"; "coloque regras [...] para não mudar o resultado lá, apenas corrigir erros"): o Claude recebe só as cenas escolhidas; a trava refaz o projeto a partir do de antes com só elas, sem o id, a fala, o texto e a pausa; sem a revisão da IA nas outras; se não servir, o projeto e os quadros voltam como estavam. A narração feita fica; o que vem depois espera.
- [x] **122h.** A referência dos quadros de controle (o Atlas 2.0 muda de propósito), a suíte, o commit e o push. Na suíte de 21/11, `test_banco_de_assets.py::test_a_montagem_do_meu_material_guarda_fotos_e_musicas_com_licenca_propria` falhou e passou sozinho, alternando (3 de 6 também no commit de antes da tarefa 122): é instável de antes, sem relação com esta tarefa (lê o banco antes de a montagem terminar de gravar).
- [x] **122j.** A revisão acusa o destaque do mapa que fica demais (pedido do Wedson: "deixar o claude mais eficiente na precisão"; perguntado se mais regras ajudariam, a resposta foi medir em vez de escrever regra): no Atlas 2.0, a linha, a área, o anel e o país pintado que atravessam 3 cenas ou mais e ficam 12 s ou mais na tela, sem "fica". Nos projetos reais: o vídeo 17 acusa a linha amarela de 20 s (S18 a S23, a do 1:27), outra linha de 20 s e o país pintado de 32 s; o vídeo 20 acusaria a linha do rasgo (S10 a S14), que ali é de propósito, e a mensagem deixa a IA manter. Só o aviso: o desenho não muda.

## Comments

**21/11, o plano de câmera do vídeo 20 refeito com o motor novo** (sem montar): S05 pelo globo de 2 s (era voo de 1,45 s sem afastar); S10 2,14 s e afasta 1,64 (era 0,70 e 0,34); S15 2,34 e 2,16 (era 0,78 e 0,46); S19 2,00 e 1,54 (era 1,22 e 0,75); S17 globo de 2 s (era 1,5). Os quadros das viradas abrem até a Terra e chegam.

**21/11, o vídeo 20 refeito com a tarefa 122: o afastamento passou do ponto.** Fora os 4 globos certos, mais 5 voos de 19° a 34° foram até a Terra inteira, parada no espaço (0:11, 0:28, 0:32, 0:43 e 1:30): a conta antiga do afastamento (até 2,5) foi feita quando o mínimo de 1 (depois 0,95) segurava, e sem o mínimo ia até o planeta. E o retrato do Wegener entrava transparente por cima do globo girando (0:55), porque o que é preso em {"x","y"} passou a entrar com a câmera andando. O Wedson: "o efeito de transição tá demais, reduza ele pra 50%"; "pode fazer o que propôs, claro se a viagem for longa pode ir mais zoom"; "n mexa no que já funciona". Agora o voo afasta o bastante para a origem e o destino caberem juntos na tela, com folga (`afasta_na_medida`: de 22° a 28°, o zoom 0,95 vai a 0,68; de 34°, 1,10 a 0,74; de perto, um pouco), a Terra inteira fica para o globo, e só o ano, o título, a faixa, o carimbo, o contador, o curtir, o escurecer e o impacto entram com a câmera andando (o retrato, a foto e o documento esperam, como antes da tarefa 122). Os globos ficam como estavam.
