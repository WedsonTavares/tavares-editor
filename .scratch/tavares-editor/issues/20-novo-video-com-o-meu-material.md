# 20: Novo vídeo com o meu material

**O que construir:** "Novo vídeo" pergunta o jeito de criar: a partir de uma pauta ou a partir do meu material. No segundo, a pasta do vídeo ganha `material/`, com subpastas por tipo, e a tela tem um campo de arrastar para cada tipo. Depois de enviar, a etapa Material lista, mede e transcreve as falas com o tempo de cada palavra. Decisões Q37 a Q39.

**Bloqueado por:** 04.

**Status:** ready-for-agent

- [ ] Criar vídeo com o jeito "meu material" cria `material/gravacoes`, `audios`, `fotos`, `musicas` e `outros`, e as etapas 6M a 9M. O jeito "pauta" continua igual.
- [ ] Enviar um arquivo pela API, com o tipo, grava na subpasta certa. Nome repetido ganha sufixo e nada é sobrescrito.
- [ ] Arquivos postos direto pelo Explorer também aparecem na lista.
- [ ] A etapa 6M mede cada mídia (duração, resolução, se tem fala) e transcreve as falas pelo VoiceStudio (falso nos testes), com o tempo de cada palavra.
- [ ] Tela: campos de arrastar por tipo, lista do material com a duração, e "Abrir pasta".
