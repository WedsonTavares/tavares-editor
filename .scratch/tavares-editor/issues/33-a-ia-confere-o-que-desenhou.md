# 33: A IA confere o que desenhou (quadro-chave do mapa)

**O que construir:** pedido do Wedson em 09/11, depois do Short 03: "no fim o sistema deve cuspir um vídeo de boa qualidade, sincronizado, com as transições corretas, desenhos que façam sentido". No Short 03 a IA escreveu o projeto.json às cegas: três cartões ficaram empilhados até o fim do vídeo, um medalhão sem nome tapou o "11 ANOS", a régua de "140 KM²" saiu com poucos pixels e o lago, que é o assunto, não apareceu. O painel só conferia o formato.

**Bloqueado por:** nada.

**Status:** done (09/11, no pcprincipal)

- [x] O motor ganha o modo `--revisao`: desenha cada cena (no meio e perto do fim) em folhas de contato com o id da cena, o tempo e a legenda, e grava `quadro-chave/revisao/relatorio.json` com os problemas medidos:
    - painéis que se cobrem (cartão, barras, gráfico, medalhão, pergaminho, título, faixa, corte, lupa, curtir) ou que cobrem a legenda;
    - elemento fora da tela;
    - palavra de `em`/`ate` que não existe na fala da cena (o elemento entraria no começo da cena, fora de sincronia);
    - régua curta demais para ler;
    - painel que fica na tela por várias cenas enquanto outros entram.
- [x] Depois de escrever o projeto, o Claude recebe as folhas e o relatório na mesma sessão, olha as imagens e corrige o projeto.json. Até 2 rodadas; o que sobrar vai junto do pedido de aprovação.
- [x] O PROJETO.md ensina o layout: quanto tempo cada elemento fica, as faixas da tela (título, painel, legenda), um painel por vez.
- [x] Nenhuma regra sai do pedido: só entra a conferência.
