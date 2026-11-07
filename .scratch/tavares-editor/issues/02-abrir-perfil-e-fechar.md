# 02: Abrir, perfil e fechar, com segurança

**O que construir:** o caminho inteiro de abrir o painel até criar o primeiro perfil, já com o visual de editor de vídeo. O atalho abre o servidor num console minimizado e o Edge em modo aplicativo. O servidor só aceita o próprio PC e exige o token da sessão. A tela "Quem está usando?" lista e cria perfis (nome e pasta do estúdio, escolhida pela janela de pastas do Windows). A janela manda sinal de vida, e o servidor desliga quando ela fecha. É o esqueleto onde todas as outras tarefas se encaixam.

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
- [x] Lançador para Windows (console minimizado e Edge em modo aplicativo) e um script equivalente para desenvolver no Linux.

## Comments

- 07/11/2026: o lançador do Windows (`ABRIR_PAINEL.bat`, console minimizado e Edge em modo aplicativo) foi escrito, mas só dá para conferir no pcprincipal. A conferência fica na lista da tarefa 19. No Linux, o caminho completo (criar perfil, F5, fechar e desligar) foi conferido com o Chrome sem janela.
