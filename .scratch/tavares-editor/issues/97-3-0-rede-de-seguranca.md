# 97: o 3.0 (vídeo longo deitado), passo 1: a rede de segurança dos Shorts

**O que construir:** pedido do Wedson em 13/11, depois da pesquisa dos canais de vídeo longo do nicho:

> "Avance pra versão 3.0 dos vídeos deitados, esses vídeos são muito bons e dão muitas views [...] n deve mexer no que já tá bom aqui."

Ele escolheu:
- o mesmo canal;
- 12 min;
- 30 qps;
- o formato do longo do Isso Virou História como modelo.

O 3.0 vai mexer no motor do mapa: os números fixos da tela em pé (o meio em 540 px, as alturas de 1920) passam a vir do formato. Antes de mexer, os Shorts ganham quadros de controle.

**Status:** done (13/11)

- [x] **Um Short de teste por visual** (`tests/motores/controle/`): pergaminho, satélite, Atlas e Atlas 2.0, com os elementos de cada um, a viagem pelo globo, a legenda e o laço.
- [x] **O teste monta os mesmos 8 quadros com dois motores:** o de agora e o de antes do 3.0 (o commit `fa5f332`, tirado do Git na hora do teste). Os quadros têm de sair idênticos, pixel por pixel, em 1080x1920.
  - Nenhuma imagem fica guardada no repositório (em PNG seriam 6,5 MB).
  - Conferido que o teste pega uma mudança: trocar a cor da palavra da legenda acusou de 6 mil a 14 mil pixels nos quadros do Atlas 2.0.
- [x] **Uma mudança pedida de propósito no Short troca o commit de referência.**

Testes: `tests/motores/test_motor_quadros_de_controle.py`.
