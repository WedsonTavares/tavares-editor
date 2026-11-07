# 21: Motor de edição do meu material (motor 3)

**O que construir:** Motor próprio e grátis que monta o vídeo a partir do material e de um roteiro de edição em JSON: cortes, legenda palavra por palavra, enquadramento vertical pelo rosto (OpenCV), zoom de ênfase, layout "você embaixo e a animação em cima", cenas de apoio e música. Sai em 1080p com NVENC e com a timeline do Premiere. Segue as convenções da tarefa 01 (pasta como argumento, progresso em JSON, modo de teste, quadro-chave e retomada). É uma prefatoração para as tarefas 22 e 23. Decisão Q40.

**Bloqueado por:** 01.

**Status:** ready-for-agent

- [ ] O roteiro de edição tem um esquema validado: trechos com arquivo, início e fim, legenda, enquadramento, zoom, cena de apoio e música.
- [ ] Saída em 1920x1080 (Longo) ou 1080x1920 (Vertical), com NVENC em qualidade alta e queda para a CPU com aviso.
- [ ] No Vertical, o enquadramento acompanha o rosto detectado. Sem rosto, fica centralizado.
- [ ] Gera a timeline do Premiere com os cortes.
- [ ] `--progresso-json`, `--teste` (material sintético, CPU), `--quadros` e retomada, como nos outros motores.
- [ ] Testes de fumaça pela linha de comando com material sintético (vídeo com tom de fala, foto e música).
