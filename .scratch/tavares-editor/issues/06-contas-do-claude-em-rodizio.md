# 06: Contas do Claude em rodízio, terminal e pedido

**O que construir:** a tela "Contas do Claude" cadastra as três assinaturas (Wedson, Wedson 81 e Dini), cada uma com o login próprio e o histórico de conversas compartilhado. Quando a conta da vez bate no limite, o painel guarda até quando ela fica bloqueada e continua a mesma etapa na próxima conta livre, retomando a mesma sessão. Em cada canal e vídeo, "Abrir no terminal" abre o Claude Code na pasta, na conta livre da vez, e "Copiar pedido" entrega o pedido da etapa. Decisões Q31 a Q34. Referência: `~/.claude-contas/contas.py`, no Linux do Wedson.

**Bloqueado por:** 04.

**Status:** done

- [x] Cadastrar uma conta cria a pasta de configuração dela na pasta de dados, com a pasta de conversas apontando para um lugar compartilhado. "Entrar" abre o terminal de login com o `CLAUDE_CONFIG_DIR` da conta (adaptador falso nos testes).
- [x] O perfil guarda a ordem das contas (padrão: Wedson → Wedson 81 → Dini).
- [x] Quando o Claude falso devolve o erro de limite com "resets 3pm", a conta fica bloqueada até as 15h, e a etapa volta à fila na próxima conta com `--resume` da mesma sessão.
- [x] Sem horário na mensagem, a conta fica bloqueada por 5 horas.
- [x] Com todas as contas bloqueadas, a etapa fica "esperando conta" com o horário da primeira que libera, a fila segue com itens que não usam o Claude, e a etapa volta sozinha quando uma conta libera (com o painel aberto).
- [x] A tela mostra cada conta como livre ou bloqueada até HH:MM.
- [x] "Abrir no terminal" abre na pasta, com a conta livre da vez.
- [x] "Copiar pedido" devolve o texto do pedido da etapa, montado como o executor monta.
- [x] Nenhum token ou login aparece em log ou resposta da API.

## Comments

- 07/11/2026:
  - Lê as mensagens de limite nos formatos que o `contas.py` já conhece: "resets 3pm", "resets Oct 9, 7am", o horário em segundos depois de "|" e o evento `rate_limit`.
  - Sem horário na mensagem, a conta fica bloqueada por 5 horas.
  - Cada nova tentativa é um pedido novo, sem mudar o anterior.
  - Com todas as contas no limite, a etapa fica "esperando conta". A fila confere quando está parada e devolve a etapa quando uma conta libera. O botão "Liberar" serve para quando você sabe que o limite já renovou.
  - Sem nenhuma conta cadastrada, o painel usa o login padrão do Claude Code do PC.
- Conferido só no Linux, com o Claude falso. O login de verdade em cada conta (terminal com `/login`) e a junção de pastas no Windows ficam na lista da tarefa 19.
- 07/11/2026, revisão (padrões e especificação), corrigido no mesmo dia, com testes novos:
  - uma execução que deu certo, mas citava "rate limit" no resumo, bloqueava a conta. Agora só conta o erro;
  - um horário de renovação no passado travava o rodízio. Agora vale a janela de 5 h;
  - o bloqueio era gravado em minutos e a conta voltava até 59 s antes de renovar. Agora é gravado em segundos;
  - conta sem login contava como livre. Agora é pulada, e, sem nenhuma com login, a etapa avisa;
  - responder sem conta livre perdia as respostas na retomada;
  - "Entrar" abria o Claude dentro da pasta do login. Agora abre numa pasta neutra;
  - o limite semanal agora mostra o dia;
  - "Abrir no terminal" também no canal.
