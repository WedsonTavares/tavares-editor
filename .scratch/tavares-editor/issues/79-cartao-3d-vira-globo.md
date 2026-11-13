# 79: o cartão 3D do Atlas vira a volta pelo globo

**O que construir:** pedido do Wedson em 13/11, com um print do vídeo 04 do Lupa no Mapa ("A maior fronteira da França é com o Brasil"): "às vezes ele vai trocar de mapa ou girar e vira um retângulo, como se fosse uma capa, por quê? [...] Tem como melhorar esse quadro? Ao invés dele, o globo continua girando, como é na maioria dos takes. Não mexa em nada que não precisa: a única coisa é ajustar essa transição de quadro, e me explique por que ela existe".

**Por que existia:** era o cartão 3D da tarefa 62 (11/11), copiado do "let's take a look" do GeoGlobeTales. A cena começava com o mapa deitado como um cartão sobre a planta azul quadriculada e se endireitava. O pedido do quadro-chave do Atlas deixava a IA usá-lo para abrir um assunto novo, até duas vezes por vídeo. No vídeo 04, ela o usou na S10, "A culpa, como sempre, é da colonização" (30,4 s).

**Status:** done (13/11)

- [x] **Motor.** A cena com `cartao_3d` (no Atlas) entra pela volta no globo, como as outras viagens: a câmera sai do mapa, a Terra inteira gira e mergulha no lugar da cena. Mesmo entre lugares perto, a volta vai até a Terra inteira (`distancia` de pelo menos `GLOBO_LONGE`), porque é a abertura de um assunto novo. O mapa nunca mais deita (`inclinacao` devolve 0), e o whoosh do cartão saiu, porque a volta tem os dela.
- [x] **Pedido do Atlas e PROJETO.md.** Para abrir um assunto novo, a cena começa com a volta pelo globo (`"globo": {}`), dentro do limite de globos do vídeo. O cartão não é mais sugerido.
- [x] **O que não muda:** a validação continua aceitando `cartao_3d` (os projetos antigos não quebram; remontados, o cartão vira a volta), e o mergulho e a neblina continuam.

**Conferido** no projeto do vídeo 04, numa cópia: de 30,5 a 32,8 s, a cena sai do mapa da Guiana, a Terra gira na luz antiga e mergulha no norte do Brasil, sem cartão.

**Sobre a duração do vídeo 04 (1 min 26 s):** está dentro do limite do Lupa no Mapa, que é de 1 min e meio (decisão de 11/11). Para um vídeo mais curto, a escolha de 1 minuto vale só para ele (tarefa 72), no Refazer do Roteiro.

Testes: `tests/motores/test_motor_transicoes_do_atlas.py` e `tests/servidor/test_atlas_textos.py`.
