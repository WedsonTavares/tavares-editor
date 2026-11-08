# 17: Atualizar pelo GitHub

**O que construir:** o botão "Atualizar" busca as novidades no repositório privado, mostra o que mudou e só então aplica. Estúdio e dados ficam intocados.

**Bloqueado por:** 16.

**Status:** feito (08/11). A conferência com o login de verdade do GitHub é na tarefa 19.

- [x] O instalador clona o repositório por HTTPS (feito na tarefa 16: o `INSTALAR.bat` sozinho baixa o painel). No primeiro uso, o Git Credential Manager (que vem com o Git para Windows) pede o login do GitHub no navegador.
- [x] "Atualizar" busca as novidades e mostra as mensagens dos commits novos antes de aplicar.
- [x] Aplicar só avança sem mesclar à força. Se houver mudança local, para e explica.
- [x] Reinstala as dependências quando elas mudaram, recompila a tela e pede para reabrir o painel.
- [x] Estúdio e pasta de dados ficam intocados (o teste confere).
- [x] Os testes usam como origem um repositório Git local de mentira.
- [x] O botão "Atualizar" fica na barra superior e avisa quando há versão nova.

**Como ficou:**

- O botão Atualizar, na barra de cima, procura as novidades ao abrir o painel (`git fetch`) e fica destacado, com o número de novidades, quando há versão nova. A janela mostra a mensagem e a data de cada commit novo.
- Aplicar faz só `git merge --ff-only`. Para e explica, sem mexer em nada, quando: há arquivo do painel mudado no PC, há commit feito só no PC, ou há uma etapa rodando na fila.
- Depois de aplicar, a fila fica pausada e o painel pede para fechar e abrir de novo (o código no disco já é o novo). O `ABRIR_PAINEL.bat` roda `servidor.instalador --preparar` na janela visível, antes de abrir o servidor: atualiza as bibliotecas do Python se o `pyproject.toml` mudou e recompila a tela se ela mudou (pelo mesmo carimbo do instalador). Nada é trocado com o servidor rodando.
- O estúdio fica fora do Git (`.gitignore`) e os dados ficam em `%LOCALAPPDATA%\TavaresEditor`: o teste confere que os dois não mudam.
- Sem internet ou sem login, a janela avisa e o painel continua normal. Pasta que não veio pelo Git (um ZIP, por exemplo): a janela explica que o INSTALAR.bat baixa o painel de novo.
- O servidor minimizado não roda a partir do `ABRIR_PAINEL.bat` (o cmd lê o .bat pela posição; se o Atualizar trocasse o arquivo com o servidor rodando dele, o cmd se perderia ao fechar). A janela do atalho prepara, abre o servidor por `cmd /c` e fecha.
- Git que não responde vira aviso em português, sem erro.
