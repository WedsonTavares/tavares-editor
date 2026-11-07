# 06: Login do Claude por perfil, terminal e pedido

**O que construir:** cada perfil usa a própria conta do Claude, e o perfil sem conta usa a do Wedson. Em cada canal e vídeo, "Abrir no terminal" abre o Claude Code naquela pasta, com o login do perfil, para conversar livremente. "Copiar pedido" entrega o pedido da etapa para colar numa conversa, se o modo automático falhar.

**Bloqueado por:** 04.

**Status:** ready-for-agent

- [ ] Cada perfil tem a sua pasta de configuração do Claude na pasta de dados, e o executor passa o `CLAUDE_CONFIG_DIR` do perfil.
- [ ] Perfil sem login próprio usa a configuração do perfil de reserva (o do Wedson). A API diz qual das duas está em uso.
- [ ] Tela do perfil: "Entrar com a minha conta do Claude" abre o terminal com a configuração daquele perfil, e a tela mostra a conta logada quando der para ler da configuração.
- [ ] "Abrir no terminal" abre o terminal na pasta, já com o Claude e a configuração do perfil (o adaptador falso registra a pasta e a variável).
- [ ] "Copiar pedido" devolve o texto do pedido da etapa, montado do mesmo jeito que o executor monta.
- [ ] Nenhum token ou login aparece em log ou em resposta da API.
