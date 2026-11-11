# 54: As regras da Fábrica sem conflito (e a pasta velha do Roma em Mapas)

**O que construir:** pedido do Wedson em 10/11: "faça uma análise geral na fábrica para ver se as informações não estão conflitando; conforme eu vou adicionando novas coisas, não quero que entre em conflito para a IA errar"; "se tiver duplicações, me fale a pasta"; "a pasta Nicho 2 - Roma em Mapas (Shorts) está em uso? Se não estiver, pode remover e organize".

**O que a análise achou:** os pedidos das etapas e a referência do motor estavam coerentes. Os conflitos estavam na skill do Roma em Mapas (v1, de 09/11, antes das regras novas: like falado no meio e "nunca no fecho", 250 a 320 palavras, título "Como Roma..." com Roma de sujeito, capa de 2 a 3 palavras, "um mapa ilustrado só" sem fotos, a paleta fixa do Short 01) e em partes velhas da skill da Fábrica (mineração de 3 semanas e 3 vídeos de 100 mil, a lista antiga de elementos "sem numpy", "antes do pacote, o painel pesquisa"). O exemplo de roteiro que vai no pedido (um roteiro aprovado de antes da regra de 1 minuto, com 290 palavras) puxava o tamanho para cima.

**Bloqueado por:** nada.

**Status:** done (10/11)

- [x] A skill da Fábrica ganhou "Quando duas regras divergem" (o pedido da etapa, as regras aprovadas, a Fábrica, a skill e o CONTEXTO do canal, e a referência do motor para o que ele desenha) e perdeu as partes velhas.
- [x] O pedido que leva a skill do canal avisa que, se ela divergir, vale a Fábrica e o pedido (e a IA anota a diferença no CONTEXTO.md). O exemplo de roteiro do Short avisa que o tamanho segue a regra de 1 minuto.
- [x] A skill do Roma em Mapas foi para a versão 2 pelo próprio painel (a v1 ficou em `skill/versoes/v01.md`), com os conflitos acertados e a "espinha curta" de até 150 palavras; o CONTEXTO.md do canal ganhou a anotação de quais anotações antigas ficaram velhas.
- [x] A pasta "Nicho 2 - Roma em Mapas (Shorts)", a origem da migração de 08/11, não estava em uso (nem no banco, nem nos pedidos): 107 dos 118 arquivos tinham cópia idêntica na pasta nova. A arte do canal no YouTube (banner, foto de perfil, marca d'água e CANAL.md), que só existia lá, foi copiada e conferida para `01 - Roma em Mapas/Canal no YouTube/`; o resto (o motor antigo, os .bat da produção manual e as licenças) foi com a pasta para a Lixeira do Windows.
- [x] `tests/servidor/test_regras_sem_conflito.py` falha se uma regra velha voltar à skill da Fábrica ou aos pedidos, se o like falado aparecer no meio, e se o motor, a validação e a referência da IA deixarem de conhecer os mesmos elementos, luzes, ambientes e visuais (o que entra num lugar e falta no outro quebra o teste).
