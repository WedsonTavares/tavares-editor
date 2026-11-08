# Tavares Editor

Painel local que produz vídeos da Fábrica de Vídeos Dark de ponta a ponta: da mineração de nichos ao pacote de publicação, passando por roteiro, narração e montagem. Roda no próprio PC, abre numa janela própria pelo atalho da Área de Trabalho e só funciona enquanto essa janela está aberta. Nada liga sozinho com o Windows.

- Produção: Windows (pcprincipal, RTX 4070 Ti SUPER).
- Desenvolvimento: Linux.
- Cada pessoa da casa tem o seu perfil, com pastas e canais separados.

## Situação

Versão 1 em construção. As 25 tarefas estão em [.scratch/tavares-editor/issues/](.scratch/tavares-editor/issues/).

| Já funciona | Próximo |
| --- | --- |
| Motores do mapa ilustrado e do documentário, com progresso, quadro-chave e modo de teste (tarefa 01) | Narração e montagem do mapa (08) |
| Servidor seguro, perfis, layout de editor, nichos e canais numerados, vozes com Ouvir (02, 03) | Ajustes e vídeo final (09) |
| Vídeo, fila única, roteiro pelo Claude Code, aprovar, reprovar, refazer, contexto por pasta (04) | Pacote de publicação (10) |
| Perguntas do Claude na tela; as três contas do Claude em rodízio (05, 06) | Instalador para Windows (16) |
| Quadro-chave do mapa: projeto de cenas pelo Claude e três quadros do motor (07) | |

## Instalar no Windows (manual, até o instalador da tarefa 16 ficar pronto)

Precisa de Python 3.12, Node, Git e FFmpeg. Abra o PowerShell e cole o bloco abaixo. Depois de colar, aperte Enter. Cada `winget` pode pedir confirmação. Se o programa já estiver instalado, o winget só avisa.

```powershell
winget install -e --id Python.Python.3.12
winget install -e --id OpenJS.NodeJS.LTS
winget install -e --id Git.Git
winget install -e --id Gyan.FFmpeg
```

Feche e abra o PowerShell (para o PATH novo valer) e cole:

```powershell
cd "$env:USERPROFILE\Desktop"
git clone https://github.com/WedsonTavares/tavares-editor.git "Tavares Editor"
cd "Tavares Editor"
git config core.hooksPath .githooks
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -e .
corepack enable
pnpm --dir tela install
pnpm --dir tela build
```

- No `git clone`, o Git abre o navegador para você entrar no GitHub. O repositório é privado, então entre com a conta **WedsonTavares**. Página para conferir: https://github.com/WedsonTavares/tavares-editor (tem de abrir, e não dar "404").
- Para abrir o painel: dois cliques em `ABRIR_PAINEL.bat`. O console do servidor fica minimizado na barra de tarefas, e o painel abre numa janela do Chrome sem barra de endereço (sem Chrome, no Edge).
- Para desligar: botão "Fechar painel" ou fechar a janela. O servidor desliga sozinho uns 20 segundos depois.
- O VoiceStudio é instalado à parte. O painel só conversa com ele quando ele está aberto, com "Motor pronto".

## Desenvolver no Linux

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
git config core.hooksPath .githooks
pnpm --dir tela install
scripts/dev.sh                 # compila a tela, recompila a cada mudança e abre o painel
scripts/dev.sh --sem-janela    # só mostra o endereço
```

Os dados do painel (banco SQLite, logins, chaves) ficam em `~/.local/share/tavares-editor`. Para usar outra pasta, defina `TAVARES_DADOS`. No Windows, eles ficam em `%LOCALAPPDATA%\TavaresEditor`.

### Testes

```bash
.venv/bin/pytest                 # tudo (os motores levam uns 30 s)
.venv/bin/pytest -m "not lento"  # só o servidor
pnpm --dir tela typecheck        # tipos da tela
```

- Os testes falam com o painel pela API HTTP, que é o único ponto de teste combinado. Os programas de fora entram por adaptadores, e nos testes são trocados por falsos.
- Os motores são testados pela linha de comando, em modo de teste. Sem FFmpeg instalado, usam o do pacote `imageio-ffmpeg`.
- Mudou a API? Regenere o contrato e os tipos da tela, senão o teste do contrato falha:

```bash
.venv/bin/python -m servidor.openapi && pnpm --dir tela tipos
```

## Estrutura

```
servidor/        API (FastAPI): segurança, perfis, ciclo de vida, adaptador do sistema
tela/            interface (React + TypeScript + Vite), tema escuro de editor de vídeo
motores/         motores de vídeo chamados pelo painel (mapa ilustrado, documentário)
tests/           testes do servidor (pela API) e dos motores (pela linha de comando)
docs/            perguntas e respostas de cada rodada e o resumo das decisões
.scratch/        especificação e tarefas (rastreador local)
referencia/      material de origem (motores originais, Short 01, planilha, anotações)
scripts/         apoio ao desenvolvimento
ABRIR_PAINEL.bat atalho de abrir no Windows
```

## Segurança

- O servidor só escuta em 127.0.0.1. Toda chamada à API precisa do token da sessão, criado a cada abertura. `Host` e `Origin` que não sejam do próprio PC são recusados, para um site aberto no navegador não conseguir mandar comandos ao painel.
- Chaves, logins e o banco ficam na pasta de dados, fora do repositório e do estúdio. O `.gitignore` cobre `dados/`, `.env`, `estudio/` e os bancos.
- A trava `.githooks/pre-commit` barra commits com cara de chave, token ou dado de perfil. Ela é ligada com `git config core.hooksPath .githooks`, uma vez por clone.

## Documentos

- [HANDOFF.md](HANDOFF.md): histórico do projeto e pendências.
- [docs/decisoes.md](docs/decisoes.md): o que foi decidido nas rodadas de perguntas.
- [.scratch/tavares-editor/spec.md](.scratch/tavares-editor/spec.md): especificação da versão 1.
- [motores/README.md](motores/README.md): como chamar os motores e o formato dos eventos de progresso.
