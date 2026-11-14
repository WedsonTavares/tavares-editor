# 100: o 3.0, passo 4: o formato Longo (deitado, em takes) no painel

**O que construir:** o formato é escolhido por vídeo, como hoje o visual e a duração. O canal e os Shorts continuam como estão.

Pedidos do Wedson (13/11):
- "fiz o bloco um e vejo se fica bom, parecido com a aprovação aqui de cada etapa";
- "bloco um sem defeitos avança pro 2, pode chamar de take 1";
- "n pode parecer junção".

**O desenho:** cada take é um **vídeo filho** do vídeo longo, como os ganchos e os cortes verticais (`pai_id`, `relacao` "take", `variante` "1" a "4"). Assim, cada take passa pelas mesmas etapas e abas de hoje:
- o quadro-chave;
- a narração;
- a montagem;
- o "Ajustes e vídeo final", onde o Wedson assiste e aprova o take ou pede ajuste.

O formato do vídeo longo no painel é o `"longo"`, que a conferência do vídeo final já confere em 1920x1080.

**Status:** done (14/11); o primeiro longo de verdade é a tarefa 101

- [x] **100a. O formato escolhido por vídeo.** No canal de mapa, o seletor "Formato" do próximo vídeo tem Short (o padrão) e Longo (deitado, em takes). O Longo grava `formato_proprio` "longo" e o visual Atlas 2.0.
- [x] **100b. O roteiro longo**, no molde do longo do Isso Virou História:
  - uns 12 minutos, em 4 takes de 3 minutos, com uns 3 capítulos com nome em cada;
  - abre dentro da cena e logo vira contra o que o título faz pensar;
  - tem uma virada que religa a atenção em cada passagem;
  - fecha voltando à pergunta do título com a resposta e o pedido falado de like e inscrição.

  O painel confere os takes e os capítulos do roteiro.
- [x] **100c. Os takes:**
  - o roteiro aprovado cria os 4 takes filhos, numa pasta dentro do vídeo longo (`takes/01`…), e só o Take 1 começa;
  - o take aprovado libera o seguinte, que começa na câmera em que ele parou;
  - o take não leva música (ela entra na junção), pacote nem métricas.
- [x] **100d. O quadro-chave do take:**
  - sai deitado, no Atlas 2.0;
  - tem a câmera de entrada, o fim limpo (menos no último take) e os capítulos do take, numerados no vídeo inteiro;
  - o pedido explica o take ao Claude.
- [x] **100e. O vídeo longo, o pai:**
  - a montagem é a junção dos takes aprovados (`juntar.py`), com a música do canal;
  - o "Ajustes e vídeo final" aprova o vídeo inteiro e mostra se alguma emenda aparece;
  - o pacote é o do vídeo longo, com a capa 16:9 e a descrição com os capítulos.

**Como ficou (14/11):**
- O take é um vídeo filho com o mesmo número do longo. O `take.json` dele guarda o número do take, quantos são e os capítulos (do roteiro aprovado); o `camera_inicial.json`, a câmera em que o take anterior parou.
- O quadro-chave do take sai a 30 quadros por segundo (o Short do Atlas 2.0 continua a 60). Fora do take, o painel tira do projeto os capítulos, a câmera de entrada e o fim limpo.
- A junção roda quando todos os takes estão aprovados. Um take aprovado de novo depois de um ajuste não refaz o seguinte: a câmera nova fica anotada para o próximo ajuste dele, e a junção roda outra vez.
- O pedido de ajuste no vídeo inteiro volta com onde está cada take ("Take 3 de 06:10 a 09:15"): o ajuste é pedido no take.
- O take fica fora do placar, das métricas e das listas de títulos que vão para o Claude.
