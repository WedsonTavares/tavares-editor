# 109: os olhos da decupagem do Material dinâmico

**O que construir:** a decupagem do Material dinâmico vê a gameplay.

Na v3 do vídeo do Hookshot, cada frase ganhou a imagem certa porque a sessão do Zelda fez um índice de miniaturas das gravações. Sem ele, a decupagem lê só o que a pessoa fala e escolhe a gameplay sem ver.

Pedido do Wedson (14/11): "pode fazer, mas sem mexer no que não precisa".

**Bloqueado por:** 102 a 105.

**Status:** done (14/11)

- [x] **A 6M do Material dinâmico faz as folhas da gameplay** em `material/folhas/`:
  - uma miniatura a cada 2 s, com o tempo no arquivo, 30 por folha;
  - só os quadros-chave são decodificados: a gravação de 9 minutos em 4K AV1 da Edilaine virou 10 folhas em 6 s;
  - rodar de novo não refaz o que não mudou;
  - no arquivo longo, o intervalo cresce, até 40 folhas por gravação.
- [x] **O pedido da decupagem lista as folhas**, com a gravação e o trecho de cada uma, para o Claude escolher a imagem de cada frase.
- [x] **Depois da decupagem, a revisão:**
  - a folha da edição (`folha-da-edicao.jpg`) mostra o que aparece na tela no meio de cada trecho, com a fala;
  - a IA confere, na mesma conversa, e corrige só o que precisa;
  - se a revisão estragar o roteiro, volta o da decupagem.
- [x] **Os outros estilos não mudam:** nada de folhas nem de revisão.
