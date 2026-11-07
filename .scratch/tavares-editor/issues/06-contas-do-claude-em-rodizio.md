# 06: Contas do Claude em rodízio, terminal e pedido

**O que construir:** a tela "Contas do Claude" cadastra as três assinaturas (Wedson, Wedson 81 e Dini), cada uma com o login próprio e o histórico de conversas compartilhado. Quando a conta da vez bate no limite, o painel guarda até quando ela fica bloqueada e continua a mesma etapa na próxima conta livre, retomando a mesma sessão. Em cada canal e vídeo, "Abrir no terminal" abre o Claude Code na pasta, na conta livre da vez, e "Copiar pedido" entrega o pedido da etapa. Decisões Q31 a Q34. Referência: `~/.claude-contas/contas.py`, no Linux do Wedson.

**Bloqueado por:** 04.

**Status:** ready-for-agent

- [ ] Cadastrar uma conta cria a pasta de configuração dela na pasta de dados, com a pasta de conversas apontando para um lugar compartilhado. "Entrar" abre o terminal de login com o `CLAUDE_CONFIG_DIR` da conta (adaptador falso nos testes).
- [ ] O perfil guarda a ordem das contas (padrão: Wedson → Wedson 81 → Dini).
- [ ] Quando o Claude falso devolve o erro de limite com "resets 3pm", a conta fica bloqueada até as 15h, e a etapa volta à fila na próxima conta com `--resume` da mesma sessão.
- [ ] Sem horário na mensagem, a conta fica bloqueada por 5 horas.
- [ ] Com todas as contas bloqueadas, a etapa fica "esperando conta" com o horário da primeira que libera, a fila segue com itens que não usam o Claude, e a etapa volta sozinha quando uma conta libera (com o painel aberto).
- [ ] A tela mostra cada conta como livre ou bloqueada até HH:MM.
- [ ] "Abrir no terminal" abre na pasta, com a conta livre da vez.
- [ ] "Copiar pedido" devolve o texto do pedido da etapa, montado como o executor monta.
- [ ] Nenhum token ou login aparece em log ou resposta da API.
