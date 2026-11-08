# 20: Novo vídeo com o meu material

**O que construir:** "Novo vídeo" pergunta o jeito de criar: a partir de uma pauta ou a partir do meu material. No segundo, a pasta do vídeo ganha `material/`, com subpastas por tipo, e a tela tem um campo de arrastar para cada tipo. Depois de enviar, a etapa Material lista, mede e transcreve as falas com o tempo de cada palavra. Decisões Q37 a Q39.

**Bloqueado por:** 04.

**Status:** done

- [x] Criar vídeo com o jeito "meu material" cria `material/gravacoes`, `audios`, `fotos`, `musicas` e `outros`, e as etapas 6M a 9M. O jeito "pauta" continua igual.
- [x] Enviar um arquivo pela API, com o tipo, grava na subpasta certa. Nome repetido ganha sufixo e nada é sobrescrito.
- [x] Arquivos postos direto pelo Explorer também aparecem na lista.
- [x] A etapa 6M mede cada mídia (duração, resolução, se tem fala) e transcreve as falas pelo VoiceStudio (falso nos testes), com o tempo de cada palavra.
- [x] Tela: campos de arrastar por tipo, lista do material com a duração, e "Abrir pasta".

## Comments

- 08/11/2026, a base: o jeito `material` na criação do vídeo (cria `material/` com as cinco subpastas), as etapas 6M a 9M com o rótulo e depois as 10 a 12, `servidor/material.py` (guardar sem sobrescrever, listar, medir pelo `ffmpeg -i`, `medir_e_transcrever`) e `VoiceStudioLocal.transcrever_palavras`. As etapas passaram a ser achadas pela chave (`POR_CHAVE`), porque 6M a 9M repetem os números 6 a 9.
- 08/11/2026, o resto:
  - as rotas `GET /api/videos/{id}/material` (a lista, com o caminho da pasta), `PUT /api/videos/{id}/material/{tipo}/{nome}` (o arquivo no corpo, em streaming, sem formulário: um vídeo de vários GB não passa pela memória) e `GET .../material/{tipo}/{nome}` (serve o arquivo). O envio recusa o vídeo de pauta (409) e o formato de outro tipo (400, com o caminho de mandar em outros). O parcial tem nome único e some se a conexão cair;
  - o executor da 6M (`Etapas._executar_material`): mede, transcreve, anota o resumo no CONTEXTO.md e explica em português quando falta material ou o VoiceStudio está fechado. Rodar de novo só mede o que é novo ou mudou;
  - na tela: o botão "Com o meu material", ao lado de "Novo vídeo" no canal, e a aba Material do vídeo (`tela/src/componentes/Material.tsx`), com um campo de arrastar por tipo, o andamento do envio, a lista com a duração, as medidas e as palavras de fala, e "Abrir pasta". O vídeo de material não mostra Original, Roteiro nem Narração;
  - conferido pela tela com o painel aberto: o envio de um áudio e de uma foto e a 6M rodando até mostrar "4 palavras" e 1920x1080.
- 08/11/2026, revisão (padrões e spec), corrigida no mesmo dia:
  - "Vídeo novo" pergunta o jeito (Q37): "Com um título" ou "Com o meu material", antes do botão;
  - o Inspetor e a Conversa mostram 6M a 9M; a lista recarrega quando a janela volta do Explorer;
  - a 6M grava o inventário a cada arquivo (se cair no meio, o que foi medido fica), lê a rotação do celular (em pé sai vertical), ignora a capa do MP3, e a transcrição leva a extensão no nome (`fala.mp4` e `fala.mov` não se misturam);
  - FFmpeg e VoiceStudio que demoram demais dão mensagem em português; a mensagem do VoiceStudio fechado é a mesma das outras etapas;
  - o envio grava fora do laço do servidor, o nome longo mantém a extensão (limite de 100 letras, pelo caminho do Windows), e o parcial de um envio que caiu some depois de 12 horas;
  - os formatos aceitos vêm da API (uma lista só, em `servidor/material.py`), com mais formatos de celular e câmera (`.mts`, `.3gp` e outros);
  - testes novos: a gravação de câmera de verdade, o celular em pé, o MP3 com capa, a queda no meio e o nome longo.
- A 7M (Decupagem) ainda não roda: é a tarefa 22. Até lá, ela não entra na fila sozinha.
