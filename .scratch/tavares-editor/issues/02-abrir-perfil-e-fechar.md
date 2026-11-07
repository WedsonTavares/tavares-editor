# 02: Abrir, perfil e fechar, com segurança

**O que construir:** o caminho inteiro de abrir o painel até criar o primeiro perfil, já com o visual de editor de vídeo. O atalho abre o servidor num console minimizado e o Edge em modo aplicativo. O servidor só aceita o próprio PC e exige o token da sessão. A tela "Quem está usando?" lista e cria perfis (nome e pasta do estúdio, escolhida pela janela de pastas do Windows). A janela manda sinal de vida, e o servidor desliga quando ela fecha. É o esqueleto onde todas as outras tarefas se encaixam.

**Bloqueado por:** nenhuma (pode começar agora).

**Status:** ready-for-agent

- [ ] Pela API: criar perfil com nome e pasta cria a pasta do estúdio; listar devolve os perfis criados; nome repetido é recusado.
- [ ] Chamada sem token, com token errado, com `Host` que não seja o endereço local ou com `Origin` estranho recebe 403.
- [ ] Sem sinal de vida por cerca de 20 s, o servidor desliga. Um F5, com o sinal voltando antes disso, não desliga.
- [ ] "Fechar painel" pela API desliga o servidor (a confirmação com a fila entra na tarefa 04).
- [ ] "Escolher pasta" chama o adaptador do sistema (falso nos testes) e devolve o caminho; cancelar não muda nada.
- [ ] Banco e dados ficam na pasta de dados do usuário, nunca no repositório nem no estúdio.
- [ ] A tela abre no tema escuro de editor (tokens da especificação), com a fonte embutida, as cinco áreas do layout (barra superior, Estúdio, Monitor, Inspetor, Fila) e textos em português.
- [ ] Os tipos TypeScript da tela são gerados do OpenAPI do servidor; a checagem de tipos e o build passam.
- [ ] Lançador para Windows (console minimizado e Edge em modo aplicativo) e um script equivalente para desenvolver no Linux.
