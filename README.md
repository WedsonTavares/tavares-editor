# Tavares Editor

Painel local que produz vídeos da Fábrica de Vídeos Dark de ponta a ponta: da mineração de nichos ao pacote de publicação, passando por roteiro, narração e montagem. Roda no próprio PC, abre numa janela própria pelo atalho da Área de Trabalho e só funciona enquanto essa janela está aberta. Nada liga sozinho com o Windows.

- Produção: Windows (pcprincipal, RTX 4070 Ti SUPER).
- Desenvolvimento: Linux.
- Cada pessoa da casa tem o seu perfil, com pastas e canais separados.

## Situação

Versão 1 em construção. As 25 tarefas estão em [.scratch/tavares-editor/issues/](.scratch/tavares-editor/issues/).

| Já funciona | Próximo |
| --- | --- |
| Motores do mapa ilustrado e do documentário, com progresso, quadro-chave e modo de teste (tarefa 01) | Conferência no Windows e o Short 02 feito pelo painel (19) |
| | Micropúblico, formato e pautas (13), estilo documentário (14) |
| Servidor seguro, perfis, layout de editor, nichos e canais numerados, vozes com Ouvir (02, 03) | |
| Vídeo, fila única, roteiro pelo Claude Code, aprovar, reprovar, refazer, contexto por pasta (04) | |
| Perguntas do Claude na tela; as três contas do Claude em rodízio (05, 06) | Mineração, pautas, métricas e o estilo documentário (11 a 14) |
| Quadro-chave do mapa; narração conferida parte por parte; montagem (07, 08) | Vídeo a partir do seu material (20 a 25) |
| Conferência do vídeo final e Pedir ajuste; pacote de publicação (09, 10) | |
| Instalador do Windows e a tela Programas (16) | |
| Trazer o Roma em Mapas para o painel (15) e o botão Atualizar pelo GitHub (17) | |
| Chave do YouTube por perfil, métricas de cada vídeo, decisão, skill do canal e placar (11) | |
| Nicho em dois caminhos, pesquisa dos nichos aquecidos (12) e apagar do painel | Conversa no Inspetor (26) |

## Instalar no Windows

O instalador confere o Python 3.12, o FFmpeg, o Node.js, o Git (com o Git Bash), o yt-dlp, o Deno e o Claude Code. Antes de instalar cada um que falta, ele pergunta "(S/N)". Depois instala as skills do Claude, prepara o painel e cria o atalho na Área de Trabalho. Nada é posto para abrir com o Windows. O VoiceStudio tem instalação própria: o instalador só avisa quando não o encontra.

**Primeira vez** (o `INSTALAR.bat` baixa o painel do GitHub sozinho):

1. Abra esta página no navegador, entrando no GitHub com a conta **WedsonTavares** (o repositório é privado): https://github.com/WedsonTavares/tavares-editor/blob/main/INSTALAR.bat. Aparece o conteúdo do `INSTALAR.bat`. Se aparecer "404", a conta do navegador não é a WedsonTavares.
2. Clique no botão **Download raw file** (a seta para baixo, à direita, logo acima do código). O arquivo vai para a pasta **Downloads**.
3. Abra a pasta Downloads (tecla Windows + E, depois **Downloads** à esquerda) e dê dois cliques em `INSTALAR.bat`. Se aparecer "O Windows protegeu o computador", clique em **Mais informações** e depois em **Executar assim mesmo**.
4. Abre uma janela chamada "Tavares Editor - instalador". Ela pergunta "(S/N)" antes de cada passo:
   - instalar o Git, se não tiver;
   - baixar o painel para a pasta **Tavares Editor** da Área de Trabalho (o Git abre o navegador para você entrar no GitHub com a conta WedsonTavares);
   - instalar cada programa que falta (aparece `ok` para o que tem e `falta` para o que não tem);
   - instalar as skills do Claude e preparar o painel.

   Responda `S` e Enter para sim, ou `N` para pular. O Windows pode pedir permissão de administrador em alguns programas.
5. No fim, a janela mostra "Tudo pronto" e o atalho **Tavares Editor** aparece na Área de Trabalho. Se faltar algo, ela diz o quê. Depois disso, use o `INSTALAR.bat` da pasta **Tavares Editor** da Área de Trabalho: rodar de novo só pergunta pelo que falta.

Se o Windows disser que não conhece o `winget`, instale o Instalador de Aplicativo da Microsoft por esta página (botão "Obter" ou "Atualizar") e rode o `INSTALAR.bat` de novo: https://apps.microsoft.com/detail/9NBLGGH4NNS1

**Usar o painel:**

- Para abrir: dois cliques no atalho **Tavares Editor** da Área de Trabalho. Para fixar na barra de tarefas: clique com o botão direito no atalho, depois em **Mostrar mais opções** e em **Fixar na barra de tarefas**. O console do servidor fica minimizado na barra de tarefas, e o painel abre numa janela do Chrome sem barra de endereço (sem Chrome, no Edge).
- Para desligar: botão "Fechar painel" ou fechar a janela. O servidor desliga sozinho uns 20 segundos depois.
- **Arrumar a tela:** arraste as divisórias entre o Estúdio, o Monitor, o Inspetor e a Fila para mudar o tamanho de cada um (dois cliques numa divisória voltam ao padrão). O painel guarda o seu jeito.
- **Configurações** (botão na barra de cima): Atualizar o painel, Programas, Contas do Claude, Chave e cota do YouTube, Tamanho da tela (de 90% a 150%) e Trocar perfil. Programas mostra a versão de cada programa e instala o que faltar, sempre com a sua confirmação.
- O VoiceStudio é instalado à parte. O painel só conversa com ele quando ele está aberto, com "Motor pronto".
- **Nicho:** o botão de nicho no Estúdio pergunta se é uma pasta que já existe ou um nicho novo; no novo, com a sua referência ou pela **pesquisa dos nichos aquecidos** (canais gringos de até 3 semanas com 3 ou mais vídeos de 100 mil views, julgados pelo Claude pelas regras da Fábrica). A lupa na linha de um nicho pesquisa canais modelo dentro dele; o relógio no topo do Estúdio lista as pesquisas guardadas.
- **Apagar:** nicho, canal e vídeo têm a lixeira na linha (passe o mouse). A pasta vai para a Lixeira do Windows ou fica onde está; a pasta que já era sua nunca vai para a Lixeira.
- **Trazer o Roma em Mapas** (uma vez só): no Estúdio, o cartão "Trazer o Roma em Mapas" pede a pasta `Videos Dark Tavares` e copia o Short 01 publicado e as pautas 02 a 06. A pasta de lá não muda.
- **Métricas:** na aba Métricas de cada vídeo ficam os números lidos do YouTube, a retenção e a taxa de cliques (copiadas do Studio) e a sua decisão. No canal, o placar lê todos os vídeos de uma vez pelo botão "Atualizar números". A chave do YouTube é grátis; o guia na tela mostra como criar, com o link de cada passo.
- **Atualizar:** quando há versão nova no GitHub, o botão **Atualizar** da barra de cima fica destacado. Ele mostra o que mudou e, se você aplicar, pede para fechar e abrir o painel. Na abertura seguinte, a janela do atalho prepara só o que mudou (pode levar um ou dois minutos).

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
- O instalador e a tela Programas são testados com programas de mentira num PATH próprio, inclusive um winget que "instala" escrevendo o programa na pasta (`tests/servidor/programas_falsos.py`). O `INSTALAR.bat` e o `instalador/instalar.ps1` só podem ser conferidos no Windows (tarefa 19).
- As skills em `skills/` são cópia das de `Videos/.claude/skills` deste Linux. Mudou uma skill lá? Copie para cá, para ela chegar ao Windows.
- Mudou a API? Regenere o contrato e os tipos da tela, senão o teste do contrato falha:

```bash
.venv/bin/python -m servidor.openapi && pnpm --dir tela tipos
```

## Estrutura

```
servidor/        API (FastAPI): segurança, perfis, ciclo de vida, adaptador do sistema
tela/            interface (React + TypeScript + Vite), tema escuro de editor de vídeo
motores/         motores de vídeo chamados pelo painel (mapa ilustrado, documentário)
tests/           testes do servidor (pela API), do instalador e dos motores (pela linha de comando)
skills/          skills do Claude que vão com o painel (fabrica-videos-dark, humanizer e as do mattpocock)
instalador/      o PowerShell que garante o Python 3.12 e o ícone do atalho
docs/            perguntas e respostas de cada rodada e o resumo das decisões
.scratch/        especificação e tarefas (rastreador local)
referencia/      material de origem (motores originais, Short 01, planilha, anotações)
scripts/         apoio ao desenvolvimento
INSTALAR.bat     instalador do Windows (chama servidor/instalador.py)
ABRIR_PAINEL.bat abre o painel no Windows (o atalho aponta para ele)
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
