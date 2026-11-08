# 16: Instalador e tela Programas

**O que construir:** um instalador para o Windows que confere os programas, pergunta antes de instalar cada um que falta, instala as skills, prepara o painel e cria o atalho na Área de Trabalho. Dentro do painel, a tela "Programas" mostra o que está instalado e permite instalar o que falta, com confirmação.

**Bloqueado por:** 02.

**Status:** feito (07/11). Falta só a conferência no Windows, que é da tarefa 19.

- [x] O instalador (um `.bat` que chama um script do PowerShell) lista o que tem e o que falta: Python 3.12, FFmpeg, Node, Git com Git Bash, yt-dlp, Deno e Claude Code.
- [x] Para cada item que falta, pergunta "Instalar <programa>? (S/N)" e só instala com S, pelo winget. O Claude Code vem pelo instalador oficial da Anthropic quando não houver pacote no winget.
- [x] Pergunta antes de instalar as skills fabrica-videos-dark, humanizer e mattpocock na pasta de skills do usuário.
- [x] Se faltar o VoiceStudio, só avisa.
- [x] Cria o ambiente Python do painel, instala as dependências, compila a tela, liga a trava de segurança do Git e cria o atalho. Não põe nada no início do Windows.
- [x] Rodar de novo só mostra o que falta.
- [x] Tela "Programas": cada programa com a versão e a situação. "Instalar" pede confirmação na tela e roda o winget (adaptador falso nos testes).

**Como ficou:**

- `INSTALAR.bat` sozinho (baixado do GitHub) instala o Git com permissão e baixa o painel por `git clone` para a Área de Trabalho (decisão Q23). Dentro da pasta do painel, ele chama `instalador/instalar.ps1`, que só garante o Python 3.12 (pergunta antes) e passa o resto para `servidor/instalador.py`. Assim quase tudo é testado aqui no Linux, com programas de mentira num PATH próprio (`tests/servidor/programas_falsos.py`).
- A lista de programas fica em `servidor/programas.py` e é a mesma do instalador e da tela Programas.
- Claude Code: o painel confere se há pacote `Anthropic.ClaudeCode` no winget. Se não houver, usa o instalador oficial (`irm https://claude.ai/install.ps1 | iex`). A confirmação, na tela e no instalador, diz isso.
- No Windows, o Git só conta como instalado com o Git Bash ao lado (`..\bin\bash.exe`), que o Claude Code usa.
- As skills contam como em dia quando cada arquivo do painel está igual na pasta do Claude; arquivo a mais lá não faz perguntar de novo.
- Fora do pedido, mas necessário para o rodízio: as skills vêm no repositório, em `skills/`. O instalador pergunta antes de copiar as que faltam ou mudaram para `%USERPROFILE%\.claude\skills`, sem mexer nas outras. Cada conta do Claude do painel ganha uma junção `skills` para essa pasta do painel, como a de `projects`.
- O instalador guarda um carimbo do que já preparou (`.venv/carimbo-tavares.txt` e `tela/carimbo-tavares.txt`) e só refaz o ambiente ou a tela quando o `pyproject.toml` ou os arquivos da tela mudam. A tarefa 17 usa o mesmo carimbo.
- A tela é compilada com `npx --yes pnpm@12.18.0` (constante `PNPM` do instalador, a versão que gerou o lockfile), sem depender do corepack. Atualizou o pnpm aqui? Atualize a constante.
- O atalho aponta para o `ABRIR_PAINEL.bat`, com o ícone `instalador/tavares.ico`.
- O `INSTALAR.bat` e o `instalar.ps1` não rodam no Linux: a conferência deles está na tarefa 19.
