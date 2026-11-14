# 98: o 3.0, passo 2: o motor do mapa deitado (1920x1080)

**O que construir:** o projeto com `"formato": "deitado"` sai em 1920x1080, com a qualidade do Atlas 2.0:
- o globo único;
- as pausas e as animações;
- o som;
- o título palavra por palavra.

Sem esse campo, o motor é o de sempre, garantido pelos quadros de controle da tarefa 97.

O que as referências mostram:
- **o Capital Financeiro** usa metade do tempo o mapa de satélite pintado e metade fotos de época em tela cheia;
- **o Isso Virou História** usa a mesma linguagem dos Shorts dele, deitada.

> Pedido do Wedson, no meio da tarefa: "cuidado pra n afetar o atlas 2.0 short em, muito cuidado".

**Status:** done (13/11)

- [x] **O tamanho da tela, o meio dela e as alturas padrão vêm do formato** (`usar_formato`, `Y`).
  - Em pé, são os números de sempre: 1080x1920 e o meio em 540.
  - Os quadros de controle dos 4 visuais (inclusive o Short do Atlas 2.0) continuam idênticos ao motor de antes do 3.0, pixel por pixel.
- [x] **O layout deitado:**
  - o título no alto (y 210);
  - a legenda perto do pé (y 940);
  - o like na lateral direita;
  - as outras alturas proporcionais;
  - o globo com o lugar no meio da tela.
- [x] **A foto de época em tela cheia** (`"tela_cheia": true`, só no deitado): entra dissolvendo por cima do mapa, com o zoom lento por dentro e a legenda pequena no canto. Não conta como painel na conferência do desenho.
- [x] **O formato é do painel.** Ele só vale no Atlas 2.0. No Short, o `"formato"` que o Claude escrever sai, e a foto em tela cheia volta para ele corrigir: o Short nunca sai deitado. O ajuste mantém o formato que o vídeo já tinha.
- [x] **O PROJETO.md tem a seção do formato deitado:** as posições em 1920x1080, a faixa da legenda e a foto em tela cheia alternando com o mapa.
- [ ] **O like no longo** (o pedido falado no fim, com o botão) entra com o roteiro longo, na tarefa 100.

Testes:
- `tests/motores/test_motor_deitado.py`;
- `tests/motores/test_motor_quadros_de_controle.py`;
- `tests/servidor/test_formato_deitado_no_projeto.py`.
