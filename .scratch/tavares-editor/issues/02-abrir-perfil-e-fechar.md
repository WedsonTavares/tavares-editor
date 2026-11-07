# 02: Abrir, perfil e fechar, com segurança

**O que construir:** o caminho inteiro de abrir o painel até criar o primeiro perfil, já com o visual de editor de vídeo. O atalho abre o servidor num console minimizado e o Chrome em modo aplicativo (o Edge fica de reserva). O servidor só aceita o próprio PC e exige o token da sessão. A tela "Quem está usando?" lista e cria perfis (nome e pasta do estúdio, escolhida pela janela de pastas do Windows). A janela manda sinal de vida, e o servidor desliga quando ela fecha. É o esqueleto onde todas as outras tarefas se encaixam.

**Bloqueado por:** nenhuma (pode começar agora).

**Status:** done

- [x] Pela API: criar perfil com nome e pasta cria a pasta do estúdio; listar devolve os perfis criados; nome repetido é recusado.
- [x] Chamada sem token, com token errado, com `Host` que não seja o endereço local ou com `Origin` estranho recebe 403.
- [x] Sem sinal de vida por cerca de 20 s, o servidor desliga. Um F5, com o sinal voltando antes disso, não desliga.
- [x] "Fechar painel" pela API desliga o servidor (a confirmação com a fila entra na tarefa 04).
- [x] "Escolher pasta" chama o adaptador do sistema (falso nos testes) e devolve o caminho; cancelar não muda nada.
- [x] Banco e dados ficam na pasta de dados do usuário, nunca no repositório nem no estúdio.
- [x] A tela abre no tema escuro de editor (tokens da especificação), com a fonte embutida, as cinco áreas do layout (barra superior, Estúdio, Monitor, Inspetor, Fila) e textos em português.
- [x] Os tipos TypeScript da tela são gerados do OpenAPI do servidor; a checagem de tipos e o build passam.
- [x] Lançador para Windows (console minimizado e Chrome em modo aplicativo) e um script equivalente para desenvolver no Linux.

## Comments

- 07/11/2026: o lançador do Windows (`ABRIR_PAINEL.bat`, console minimizado e Chrome em modo aplicativo) foi escrito, mas só dá para conferir no pcprincipal. A conferência fica na lista da tarefa 19. No Linux, o caminho completo (criar perfil, F5, fechar e desligar) foi conferido com o Chrome sem janela.
- 07/11/2026, revisão (padrões e especificação), corrigido no mesmo dia:
  - o sinal de vida saía de um temporizador da página, que o Chrome segura com a janela minimizada. Isso desligaria o painel. Agora ele sai de um Worker, com uma trava de página;
  - `/docs`, `/redoc` e `/openapi.json` respondiam sem token. Foram desligados;
  - um token com acento derrubava o pedido com erro 500. Agora dá 403;
  - um `Host` sem a porta era aceito. Agora é recusado;
  - um caminho com `..` era gravado sem resolver, e dois perfis podiam usar a mesma pasta. Os dois casos agora são resolvidos ou recusados;
  - o INSERT e o mkdir podiam correr juntos. Agora a pasta só é criada depois do INSERT dar certo;
  - os erros de validação agora vêm em português;
  - todas as cores viraram tokens, e o texto da régua passou a ter contraste AA;
  - o servidor foi dividido em rotas por módulo, e o ciclo de vida virou uma classe;
  - nos testes, o apoio saiu do `conftest`, e a checagem de tipos da tela passou a rodar no pytest.
- Ficou para outras tarefas: o resumo da fila e a confirmação com o número de itens (04), a situação da placa (08) e o botão Atualizar (17). A situação do VoiceStudio entrou na 03.
- Navegador: o Wedson usa o Chrome. O painel abre no Chrome em modo aplicativo, com o Edge de reserva.
