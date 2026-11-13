# 89: o Atlas 2.0, passo 3: as animações novas

**O que construir:** as animações do Short de referência que o modelo da Bolívia testou em 13/11. Elas valem só no Atlas 2.0. O painel recusa cada uma nos outros visuais, com o motivo em português.

**Status:** done (13/11)

- [x] **`contador`:** o número que sobe ("0" a "400 km"), escrito em português ("3.800", "2,5"), com a legenda pequena embaixo. Quando chega, dá uma batidinha e toca o ding.
- [x] **`selo`:** a bandeira redonda com aro branco e sombra, presa no meio do país e girando com o globo, com o nome se pedir.
- [x] **`contorno`:** o contorno dourado que se desenha em volta do país ou do estado, com brilho e sem som.
- [x] **`carimbo`:** o texto que entra grande, cai no lugar em 0,18 s e treme, com o boom (no máximo um a cada 6 s, como o boom de sempre).
- [x] **`miniatura`:** a régua brasileira. O estado ou o país em miniatura, amarelo com a borda branca, com o texto embaixo ("≈ Pernambuco + Alagoas"), no máximo 4 lugares.
- [x] **`anel`:** as ondas que pulsam em volta de um ponto do mapa, sem som.
- [x] **O painel valida cada campo:**
  - o contador sem `valor`;
  - o selo de um país sem bandeira;
  - o lugar que não existe;
  - o carimbo sem `texto`;
  - o anel sem ponto do mapa.
- [x] **Onde elas aparecem:**
  - a conferência do desenho trata o contador, o carimbo e a miniatura como painéis, e o selo como preso no mapa;
  - o pedido do quadro-chave do Atlas 2.0 ensina quando usar cada uma;
  - o PROJETO.md tem uma seção para cada.

Testes:
- `tests/motores/test_motor_atlas2_animacoes.py`;
- `tests/servidor/test_atlas2_no_painel.py`.
