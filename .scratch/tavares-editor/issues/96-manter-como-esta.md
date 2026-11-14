# 96: manter como está (a etapa parada com perguntas é aprovada sem rodar de novo)

**O que construir:** o vídeo 05 do Lupa no Mapa (Ilhas Diomedes), em 13/11.

**O que aconteceu:**
1. O Wedson pediu um ajuste ("final ficou cortado").
2. A etapa 10 parou com uma pergunta cujas duas opções mudavam o vídeo.
3. Na Conversa, ele escreveu "já tá tudo certo, n mexa mais em nada, avance pra proxima etapa".
4. A Conversa não chega à etapa, e, com a pergunta pendente, o Aprovar não vale. Para destravar, ele respondeu à pergunta, e toda resposta roda a etapa de novo: a opção escolhida foi aplicada, e o vídeo, remontado.

> "Pediu alguns detalhes na etapa aqui para eu aprovar. Porém, abriu umas perguntas na conversa [...] Inclusive eu falei para não mexer. [...] Eu tive que aceitar as recomendações [...] e começou a rodar tudo de novo."

**Status:** done (13/11)

- [x] **"Manter como está e aprovar"** (`POST /api/etapas/{id}/manter`, `Etapas.manter`). Vale na etapa parada com perguntas, numa etapa que você aprova e que já tem o resultado pronto: no Ajustes, o vídeo final; nas outras, os arquivos que ela entrega.
  - As perguntas vão para `perguntas/rodada-NN-descartada.json`, sem resposta, e nada roda de novo.
  - O CONTEXTO.md e a Conversa registram que você manteve.
  - A etapa é aprovada, e a seguinte é liberada.
- [x] **O botão aparece em dois lugares:**
  - no cartão da etapa, ao lado de "Responder perguntas";
  - no formulário das perguntas, na Conversa, com o aviso de que responder roda a etapa de novo.

  A tela sabe quando ele vale pelo `pode_manter` da etapa e das perguntas.
- [x] **Sem resultado pronto, não há o que manter.** É o caso do primeiro roteiro, por exemplo: o painel pede para responder.
- [x] **O pedido da Conversa** diz que ela não muda as etapas. Quando o Wedson disser que está tudo certo ou que não é para mexer, ela indica esse botão, em vez de mandar responder.
- [x] **A numeração das rodadas conta as descartadas**, e nenhum arquivo é sobrescrito.

Responder às perguntas continua rodando a etapa, como sempre.

Testes: `tests/servidor/test_manter_como_esta.py` (e os de `test_perguntas.py`, sem mudança).
