# 01: Motores dentro do painel

**O que construir:** o motor do mapa ilustrado (Short 01) e o motor do documentário (Vídeo 01) passam a fazer parte do repositório do painel, prontos para o painel chamar. Eles continuam gerando o mesmo vídeo de hoje e ganham o que o painel precisa: progresso que uma máquina consegue ler, a opção de gerar só alguns quadros (para o quadro-chave) e um modo de teste que roda sem VoiceStudio, sem placa e sem internet. É uma prefatoração: deixa as tarefas de estilo fáceis.

**Bloqueado por:** nenhuma (pode começar agora).

**Status:** ready-for-agent

- [ ] Os dois motores ficam numa área própria de motores no repositório, com os assets do mapa. A pasta `referencia/` fica como está.
- [ ] Cada motor recebe a pasta do vídeo como argumento e não escreve fora dela (hoje o do documentário roda de dentro da pasta).
- [ ] Com a opção de progresso, cada motor imprime um evento JSON por linha (fase, feito, total, mensagem), sem perder o log atual.
- [ ] Opção de quadros: o motor do mapa gera em PNG só os instantes pedidos; o do documentário gera a capa e a grade das imagens escolhidas.
- [ ] Modo de teste nos dois: narração muda com tempo estimado (sem VoiceStudio), codificação pela CPU e, no documentário, imagens locais de exemplo em vez do Wikimedia.
- [ ] Rodar de novo continua de onde parou (quadros, narrações e imagens prontos são pulados), como hoje.
- [ ] Teste de fumaça (marcado como lento) roda cada motor em modo de teste num projeto mínimo e confere com o ffprobe a resolução e a duração do MP4.
