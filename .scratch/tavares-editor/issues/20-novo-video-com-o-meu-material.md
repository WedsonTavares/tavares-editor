# 20: Novo vídeo com o meu material

**O que construir:** "Novo vídeo" pergunta o jeito de criar: a partir de uma pauta ou a partir do meu material. No segundo, a pasta do vídeo ganha `material/`, com subpastas por tipo, e a tela tem um campo de arrastar para cada tipo. Depois de enviar, a etapa Material lista, mede e transcreve as falas com o tempo de cada palavra. Decisões Q37 a Q39.

**Bloqueado por:** 04.

**Status:** in-progress (base feita em 08/11; ver "Onde parou")

- [ ] Criar vídeo com o jeito "meu material" cria `material/gravacoes`, `audios`, `fotos`, `musicas` e `outros`, e as etapas 6M a 9M. O jeito "pauta" continua igual.
- [ ] Enviar um arquivo pela API, com o tipo, grava na subpasta certa. Nome repetido ganha sufixo e nada é sobrescrito.
- [ ] Arquivos postos direto pelo Explorer também aparecem na lista.
- [ ] A etapa 6M mede cada mídia (duração, resolução, se tem fala) e transcreve as falas pelo VoiceStudio (falso nos testes), com o tempo de cada palavra.
- [ ] Tela: campos de arrastar por tipo, lista do material com a duração, e "Abrir pasta".

**Onde parou (08/11, no Linux):**
- Pronto:
    - o jeito `material` na criação do vídeo, que cria `material/` com as cinco subpastas;
    - as etapas 6M a 9M (com o rótulo) e depois as 10 a 12;
    - `servidor/material.py`: `guardar` sem sobrescrever, `listar` (o que veio pelo Explorer também aparece), `medir` pelo `ffmpeg -i` e `medir_e_transcrever`, que grava `material/inventario.json` e `material/transcricoes/`;
    - `VoiceStudioLocal.transcrever_palavras`, com o tempo de cada palavra;
    - as etapas passaram a ser achadas pela chave (`POR_CHAVE`), porque 6M a 9M repetem os números 6 a 9.

  Teste: `tests/servidor/test_roteiro_a_mao.py::test_video_com_o_meu_material_nasce_com_as_pastas_e_as_etapas_6m_a_9m`.
- Falta:
    - as rotas de envio (`PUT /api/videos/{id}/material/{tipo}/{nome}`, com o corpo em streaming, sem o python-multipart), de lista e de servir o arquivo;
    - o executor `_executar_material` em `servidor/etapas.py`, com `VoiceStudioFechado` virando falha em português;
    - o `transcrever_palavras` no `VoiceStudioFalso` e os testes da 6M;
    - na tela, a escolha "a partir do meu material" no canal e a aba Material (campos de arrastar por tipo, a lista com a duração, "Abrir pasta").
