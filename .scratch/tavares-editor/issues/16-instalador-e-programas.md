# 16: Instalador e tela Programas

**O que construir:** um instalador para o Windows que confere os programas, pergunta antes de instalar cada um que falta, instala as skills, prepara o painel e cria o atalho na Área de Trabalho. Dentro do painel, a tela "Programas" mostra o que está instalado e permite instalar o que falta, com confirmação.

**Bloqueado por:** 02.

**Status:** ready-for-agent

- [ ] O instalador (um `.bat` que chama um script do PowerShell) lista o que tem e o que falta: Python 3.12, FFmpeg, Node, Git com Git Bash, yt-dlp, Deno e Claude Code.
- [ ] Para cada item que falta, pergunta "Instalar <programa>? (S/N)" e só instala com S, pelo winget. O Claude Code vem pelo instalador oficial da Anthropic quando não houver pacote no winget.
- [ ] Pergunta antes de instalar as skills fabrica-videos-dark, humanizer e mattpocock na pasta de skills do usuário.
- [ ] Se faltar o VoiceStudio, só avisa.
- [ ] Cria o ambiente Python do painel, instala as dependências, compila a tela, liga a trava de segurança do Git e cria o atalho. Não põe nada no início do Windows.
- [ ] Rodar de novo só mostra o que falta.
- [ ] Tela "Programas": cada programa com a versão e a situação. "Instalar" pede confirmação na tela e roda o winget (adaptador falso nos testes).
