# 99: o 3.0, passo 3: os takes, os capítulos e a junção

**O que construir:** o vídeo longo é feito em **takes** do tamanho que o painel já domina. O primeiro longo tem 4 takes de uns 3 minutos, com uns 3 capítulos de 1 minuto em cada um, como os 12 capítulos do longo do Isso Virou História.

> Pedido do Wedson, 13/11: "podemos avaliar os blocos, por exemplo fiz o bloco um e vejo se fica bom, parecido com a aprovação aqui de cada etapa"; "bloco um sem defeitos avança pro 2, pode chamar de take 1".

O nome é "take" porque "cena" já é cada trecho do projeto (S01, S02).

**Status:** done no motor (14/11); a aprovação take a take vem com o painel, na tarefa 100

- [x] **Cada take é uma pasta do vídeo** (`takes/01`, `takes/02`…), com o projeto, a narração e as fotos dele, montada sozinha pelo motor, sem música.
  - A aprovação take a take fica no painel (tarefa 100): o Take 1 aprovado libera o Take 2.
  - Um ajuste refaz só o take que precisa.
- [x] **A câmera de entrada** (`"camera_inicial"` no projeto do take): o take começa onde a câmera do anterior parou e viaja até a primeira cena, sem pulo na emenda.
- [x] **Os capítulos** (`"capitulos"` no projeto do take, cada um com o título e o `em`):
  - o título do capítulo entra na tela deitada, no alto à esquerda, por uns segundos;
  - a junção calcula os tempos para a descrição.
- [x] **A junção** (`motores/mapa/juntar.py`):
  - emenda os takes;
  - põe a música do vídeo contínua por cima de tudo, abaixando quando a voz fala, e acerta o volume do todo (−14 LUFS);
  - grava `capitulos.json` com os tempos ("00:00 …"), no formato que o YouTube aceita: o primeiro em 0:00, pelo menos 3, cada um com 10 s ou mais.

> Pedido do Wedson no meio da tarefa: "n pode parecer junção, no fim deve ficar liso liso".

**Como a emenda fica lisa:**
- **A câmera:** o take seguinte começa no enquadramento em que o anterior parou e só então viaja.
- **A tela:** o take que não é o último termina com o mapa limpo (`"fim_limpo"`), porque os elementos saem com a animação deles antes do fim.
- **O som:** a música é uma faixa só, posta na junção.
- **A imagem:** é codificada uma vez só, pela placa.
- **A conferência:** a junção mede cada emenda quadro a quadro e grava `emendas.json`. O teste prova que a emenda contínua sai "lisa" e que a emenda com salto é acusada.

Testes:
- `tests/motores/test_motor_takes.py`;
- `tests/motores/test_motor_juntar.py`;
- `tests/motores/test_motor_quadros_de_controle.py` (os Shorts continuam idênticos).
