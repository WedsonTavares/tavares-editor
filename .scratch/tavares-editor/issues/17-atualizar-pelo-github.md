# 17: Atualizar pelo GitHub

**O que construir:** o botão "Atualizar" busca as novidades no repositório privado, mostra o que mudou e só então aplica. Estúdio e dados ficam intocados.

**Bloqueado por:** 16.

**Status:** ready-for-agent

- [x] O instalador clona o repositório por HTTPS (feito na tarefa 16: o `INSTALAR.bat` sozinho baixa o painel). No primeiro uso, o Git Credential Manager (que vem com o Git para Windows) pede o login do GitHub no navegador.
- [ ] "Atualizar" busca as novidades e mostra as mensagens dos commits novos antes de aplicar.
- [ ] Aplicar só avança sem mesclar à força. Se houver mudança local, para e explica.
- [ ] Reinstala as dependências quando elas mudaram, recompila a tela e pede para reabrir o painel.
- [ ] Estúdio e pasta de dados ficam intocados (o teste confere).
- [ ] Os testes usam como origem um repositório Git local de mentira.
- [ ] O botão "Atualizar" fica na barra superior e avisa quando há versão nova.
