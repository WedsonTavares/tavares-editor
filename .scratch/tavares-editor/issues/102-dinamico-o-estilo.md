# 102: o estilo Material dinâmico (o perfil da Edilaine)

**O que construir:** um estilo novo de canal, o **Material dinâmico**, para o perfil Edilaine Tavares. Nele, o vídeo é feito com o material dela (gameplay, voz, apresentadora, sons e emojis), com a qualidade que a sessão do Zelda aprendeu (pasta `Desktop\Edilaine Tavares`, a v3 do vídeo do Hookshot). Existem o Short (vertical) e o vídeo longo (deitado).

Pedidos do Wedson (14/11):
- "hoje ela vai usar o sistema, o editor Tavares, para criar os próximos vídeos";
- "o vídeo dela é mais nesse sentido aí de mandar o conteúdo lá, o áudio, o vídeo, emojis e sons, tudo dentro da pasta Edilaine Tavares";
- "esse aqui seria um novo estilo de vídeo com base no que nós já sabemos";
- "não mexa em nada que já foi feito", nem no Atlas 2.0, no 3.0 e no vídeo deitado.

**Bloqueado por:** 104.

**Status:** done (14/11)

- [x] O catálogo tem o estilo `dinamico` ("Material dinâmico"), com Short e vídeo longo. Os outros estilos não mudam.
- [x] No canal desse estilo, todo vídeo é do jeito "meu material", e a tela só oferece "Com o meu material". Criar pelo título é recusado com o motivo.
- [x] As etapas 6M a 9M e de 10 a 12 rodam nesse estilo, como no meu material de hoje.
- [x] O pedido da decupagem desse estilo leva as regras de qualidade (`motores/edicao/DINAMICO.md`). Os outros vídeos de material recebem o pedido de sempre.
  - As regras vêm de `01_regras_gerais/` e do registro das versões da sessão do Zelda: gancho no primeiro segundo com a imagem mais bonita; vinheta curta depois do gancho; um pedido de like só, depois do resultado principal; coração e tela final; cartão só no ponto crucial, nunca em cima de texto do jogo; cortes nas pausas da voz; algo novo na tela a cada 2 a 3 s no Short e a cada 3 a 5 s no longo; de 3 a 5 efeitos sonoros a cada 30 s; no Short, legenda palavra por palavra e laço; no longo, sem legenda corrida.

**Como ficou (14/11):** o estilo `dinamico` no catálogo (`servidor/estilos.py`). A rota recusa o vídeo pelo título e aceita o Short e o longo pelo material (`formato_proprio` 'longo', sem visual do mapa). Na tela, o canal desse estilo mostra só "Vídeo novo" com Short ou Vídeo longo, sem as pautas. As regras de qualidade ficam em `motores/edicao/DINAMICO.md`, que só a decupagem desse estilo recebe; a referência de sempre (ROTEIRO.md) não mudou.
