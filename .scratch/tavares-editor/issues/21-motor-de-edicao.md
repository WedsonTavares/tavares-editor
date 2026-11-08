# 21: Motor de edição do meu material (motor 3)

**O que construir:** Motor próprio e grátis que monta o vídeo a partir do material e de um roteiro de edição em JSON: cortes, legenda palavra por palavra, enquadramento vertical pelo rosto (OpenCV), zoom de ênfase, layout "você embaixo e a animação em cima", cenas de apoio e música. Sai em 1080p com NVENC e com a timeline do Premiere. Segue as convenções da tarefa 01 (pasta como argumento, progresso em JSON, modo de teste, quadro-chave e retomada). É uma prefatoração para as tarefas 22 e 23. Decisão Q40.

**Bloqueado por:** 01.

**Status:** done

- [x] O roteiro de edição tem um esquema validado: trechos com arquivo, início e fim, legenda, enquadramento, zoom, cena de apoio e música.
- [x] Saída em 1920x1080 (Longo) ou 1080x1920 (Vertical), com NVENC em qualidade alta e queda para a CPU com aviso.
- [x] No Vertical, o enquadramento acompanha o rosto detectado. Sem rosto, fica centralizado.
- [x] Gera a timeline do Premiere com os cortes.
- [x] `--progresso-json`, `--teste` (material sintético, CPU), `--quadros` e retomada, como nos outros motores.
- [x] Testes de fumaça pela linha de comando com material sintético (vídeo com tom de fala, foto e música).

## Comments

- 08/11/2026, feita no Linux:
  - o esquema: `servidor/roteiro_de_edicao.py` (pydantic, campos estritos), com o erro em português, o trecho e o campo. Confere também se os arquivos estão em `material/` e, quando a 6M já mediu, se o trecho cabe na duração. O motor importa o mesmo módulo. A referência para o Claude está em `motores/edicao/ROTEIRO.md`;
  - o motor: `motores/edicao/editar_material.py`. Cada trecho é montado à parte (`_montagem/edicao/trecho_NN_<assinatura>.mkv`, com som PCM) e depois tudo é juntado sem codificar de novo. A música abaixa sozinha na fala (sidechain), e o volume final fica em -14 LUFS;
  - o Vertical corta uma janela 9:16 que segue o rosto: o OpenCV acha o rosto a cada meio segundo, e o corte liga os pontos suavizados. Sem rosto, ou sem o OpenCV, fica no centro. O OpenCV ficou na série 4 (`opencv-python-headless>=4.8,<5`), porque a 5 tirou o detector de rosto que vem junto;
  - o zoom de ênfase entra com rampa de 0,25 s, e a foto, com uma aproximação lenta. As cenas de apoio vão "cima" (no Vertical, a cena em cima e você embaixo; no Longo, você num quadrinho) ou em tela cheia;
  - a legenda vai palavra por palavra, em blocos curtos, com a palavra da vez em amarelo, na Montserrat Black do mapa. O nome da fonte é lido de dentro do arquivo: ele se chama "Montserrat Thin" por dentro, e pelo nome do arquivo o libass caía numa fonte reserva, fina;
  - a timeline do Premiere (XML do Final Cut Pro) aponta para os arquivos originais, com V1 os trechos, V2 as cenas de apoio, A1 o som e A2 a música;
  - NVENC em qualidade alta, com queda para a CPU e aviso ("processador (libx264)" no log, que a conferência do vídeo reconhece);
  - testes: o esquema (`tests/servidor/test_roteiro_de_edicao.py`), as contas sem FFmpeg (`tests/motores/test_edicao_funcoes.py`) e a fumaça do motor (`tests/motores/test_motor_edicao.py`: Vertical, Longo, retomada, quadros, roteiro de verdade, roteiro errado e o corte seguindo um rosto que anda).
- 08/11/2026, revisão (padrões e spec) e pedido do Wedson, corrigidos no mesmo dia:
  - a legenda tem estilo por vídeo (`legenda` como objeto: fonte, cores, palavras por vez, tamanho, altura, maiúsculas, pulinho). Sem pedido, sai o padrão; o Wedson troca pela Conversa, só naquele vídeo ("Pedir correção" na Decupagem);
  - a fonte vai com um nome só dela ("Tavares Montserrat-Black"): as três Montserrat do mapa se chamam "Montserrat Thin" por dentro, e uma Montserrat instalada no Windows poderia tomar o lugar;
  - "você embaixo" pega a faixa da altura do rosto, e a legenda sobe para a linha do meio enquanto a cena está em cima;
  - o esquema ganhou `cortes` (o que saiu e por quê), `verticais` (os cortes verticais filhos) e o `inicio` do vídeo de apoio; recusa música como apoio, caminho fora de `material/` e vídeo de apoio que passa do fim; e o erro sai em português;
  - o rosto é procurado em quadros que o FFmpeg entrega (o OpenCV no Windows falha com acento no caminho);
  - GIF, AVIF e HEIC viram PNG antes; vídeo todo em silêncio não quebra o ajuste de volume; o vídeo de apoio que acaba antes não dobra a sua faixa; o FFmpeg do winget entra no PATH também para a medição;
  - o trecho montado tem o nome só pela assinatura (um trecho novo no começo não refaz os seguintes), que passou a contar o estilo da legenda e o OpenCV, e não conta o `motivo`.
- A conferência no pcprincipal (NVIDIA, o seu rosto, a timeline no Premiere) entrou na lista da tarefa 19.
