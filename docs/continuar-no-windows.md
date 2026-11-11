# Continuar o desenvolvimento no Windows (pcprincipal)

Guia para o Wedson e para o Claude Code que for aberto no pcprincipal, a partir de 08/11/2026. Até aqui o painel foi desenvolvido num Linux e só rodou de verdade no Windows. Daqui em diante, os ajustes podem ser feitos direto no Windows, onde ficam o VoiceStudio, a placa NVIDIA, o FFmpeg de verdade e os vídeos.

Leia junto: `HANDOFF.md` (histórico e estado de cada tarefa), `docs/decisoes.md` (o que foi decidido com o Wedson) e `CLAUDE.md` (as regras).

## Onde está cada coisa no pcprincipal

| O quê | Onde |
| --- | --- |
| O painel (um clone do GitHub feito pelo `INSTALAR.bat`) | `C:\Users\wedso\Desktop\Tavares Editor` |
| Os vídeos (o estúdio do perfil do Wedson) | `C:\Users\wedso\Desktop\Videos Dark Tavares` |
| Banco, contas do Claude e chave do YouTube (fora do Git) | `%LOCALAPPDATA%\TavaresEditor` (`C:\Users\wedso\AppData\Local\TavaresEditor`) |
| O código, para desenvolver (clone de trabalho do Claude Code) | `C:\Users\wedso\Desktop\Códigos Wedson Tavares\tavares-editor` |
| Python do painel | `C:\Users\wedso\Desktop\Tavares Editor\.venv\Scripts\python.exe` |
| ComfyUI (as figurinhas do Atlas, tarefa 61b), com o FLUX.1 schnell e o BiRefNet. O painel liga e desliga sozinho e pede uns 20 GB de memória livre | `D:\ComfyUI\ComfyUI_windows_portable` (outro lugar: a variável `TAVARES_COMFYUI`) |

## Como trabalhar no código

Abra no VS Code com o Claude Code a pasta do código para desenvolver (`Códigos Wedson Tavares\tavares-editor`, na tabela acima), nunca a pasta instalada do painel. Antes de mexer, `git pull` para trazer o que veio do Linux.

Depois de mexer: rode os testes, faça o commit e o `git push`; o painel recebe pelo botão Atualizar. Desde a tarefa 49, o botão **Atualizar** do painel não trava mais com mudança local sem commit. Ele guarda a mudança (o .patch e a cópia de cada arquivo) em `mudancas-guardadas/` da pasta de dados, devolve o arquivo à versão do GitHub e segue. Mudança no painel se faz aqui, no projeto de desenvolvimento, e nunca na pasta instalada: o Claude que o painel abre já é proibido de editar lá.

## Preparar o ambiente de desenvolvimento (uma vez)

No PowerShell, na pasta do painel:

```powershell
cd "$env:USERPROFILE\Desktop\Tavares Editor"
git config core.hooksPath .githooks
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
npx --yes pnpm@12.18.0 --dir tela install --config.strict-dep-builds=false
```

- O `.[dev]` traz o pytest, o httpx e um FFmpeg embutido para os testes.
- O `core.hooksPath` liga a trava que barra chave e token no commit (AIza…, sk-ant-…).
- O pnpm vai pelo `npx`, na mesma versão que o instalador usa (12.18.0), sem instalar nada a mais. Sem o `--config.strict-dep-builds=false`, o pnpm 12 sai com erro ("Ignored build scripts: esbuild"), mas a tela compila sem esse script. O instalador e o Atualizar usam a mesma opção desde 09/11; antes, a recompilação da tela pela abertura podia falhar quando um commit mudasse a tela.

## Rodar

| O quê | Comando (na pasta do painel) |
| --- | --- |
| Todos os testes (uns 3 minutos) | `.\.venv\Scripts\python.exe -m pytest -q` |
| Os testes de um arquivo | `.\.venv\Scripts\python.exe -m pytest -q tests\servidor\test_documentario.py` |
| Compilar a tela | `npx --yes pnpm@12.18.0 --dir tela build` |
| Depois de mudar uma rota da API | `.\.venv\Scripts\python.exe -m servidor.openapi` e depois `npx --yes pnpm@12.18.0 --dir tela tipos` (o teste `test_contrato` cobra isso) |
| Abrir o painel | o atalho Tavares Editor, ou `ABRIR_PAINEL.bat` |
| Um motor sozinho, sem VoiceStudio e pela CPU | `.\.venv\Scripts\python.exe motores\mapa\mapa_shorts.py "<pasta do vídeo>" --teste` (ver `motores/README.md`) |

No Windows, uns dez testes são pulados de propósito, com o motivo na saída. Eles usam programas de mentira escritos como script de Linux (com `#!` e `chmod`) e rodam só no Linux. O resto tem de passar.

## As regras continuam as mesmas

- Responder em português do Brasil.
- Perguntar antes de publicar, gastar dinheiro, apagar arquivo ou fazer algo sem volta. Nada roda sozinho nem liga com o Windows.
- Fluxo de desenvolvimento: teste primeiro (`tdd`), depois a revisão em dois eixos (`code-review`: padrões e spec), e só então o commit.
- Commits sem a linha `Co-Authored-By`.
- Push: no Linux foi por SSH com a conta WedsonTavares. No Windows, o `git push` normal usa o Git Credential Manager, o mesmo login do botão Atualizar.
- Os testes nunca chamam o Claude de verdade: usam o `ClaudeFalso` de `tests/servidor/apoio.py`.
- Todo texto que vai ser publicado passa pela skill `humanizer`.
- Ao fim de cada etapa importante, atualizar o `HANDOFF.md` e a tarefa em `.scratch/tavares-editor/issues/`.

## Diferenças entre Linux e Windows que já deram problema

1. **Opções de processo.** No Windows, "grupo próprio" e "sem janela" mexem os dois em `creationflags`. Repetidos no `Popen`, dão `got multiple values for keyword argument 'creationflags'`, e o roteiro do Short 02 caiu assim. Para juntar as duas, use `servidor/processos.py: juntar(...)`.
2. **`cmd /c start`.** O primeiro argumento entre aspas é o título da janela. Sem espaço, o Python não põe as aspas e o `start` tenta abrir o título como programa. Por isso os títulos têm espaço ("Claude Code", "Acompanhar ao vivo").
3. **Arquivos de lote e PowerShell.** O `.bat` tem de ter quebra de linha CRLF e só ASCII na parte do cmd. O `.ps1` precisa de BOM para o PowerShell 5 ler os acentos. `tests/servidor/test_arquivos_do_windows.py` confere os dois.
4. **Caminhos.** Têm espaço e acento ("Área de trabalho", "Videos Dark Tavares"). Use `Path` sempre, nunca monte caminho com `/` na mão.
5. **Lixeira e junções.** Apagar manda para a Lixeira (`servidor/sistema.py`). As skills chegam a cada conta do Claude por junção (`mklink /J`).
6. **Placa de vídeo.** O NVENC só existe no pcprincipal; no Linux tudo sai pela CPU. A conferência do vídeo final acusa a queda para a CPU pelo log ("CPU" no mapa, "processador (libx264)" no documentário).
7. **yt-dlp.** Precisa estar atualizado e precisa do Deno. A versão de abril de 2024 devolve a aba de Shorts vazia. Com a de outubro de 2026, a busca do original do Short 02 no @MapExtraa funcionou (achou o `T28kXhmtyfo`).
8. **FFmpeg.** O do winget (Gyan.FFmpeg) traz o ffprobe. O painel mede a mídia pelo `ffmpeg -i`, que funciona sem o ffprobe.
9. **Saída dos motores (11/11).** No Windows, a saída por cano usava o cp1252, e o caminho com emoji ("a pé 🚶🌍") derrubava o motor no fim do quadro-chave. O painel manda os motores escreverem em UTF-8, cada motor se garante sozinho e a pasta nova não leva emoji.
10. **Memória para o ComfyUI (11/11).** O FLUX carrega uns 17 GB. Com o VoiceStudio aberto sobravam de 8 a 12 GB de memória virtual, e o ComfyUI caía levando outros programas junto. A paginação ficou no C:, de 16 a 40 GB (a do D: o Windows nunca criou), e o painel não liga o ComfyUI com menos de 20 GB livres.

## Estado das tarefas em 08/11/2026

- **Feitas e enviadas:** 01 a 17, 26 a 29, a 13 (etapas do canal) e a 14 (documentário). Além delas:
    - Fila por vídeo, com X para tirar bloco e "Acompanhar ao vivo".
    - Tempo exato no player, com marcas.
    - Roteiro editado na tela.
    - Regra do pedido de like na skill.
    - Tarefa 30 na parte do Linux (repetição na fala avisada em quatro lugares), o botão de like no mapa (tarefa 31) e a regra proposta pela Conversa (tarefa 32).
- **A 19:** é a conferência no pcprincipal, com o Wedson. A lista está em `.scratch/tavares-editor/issues/19-*.md`.
- **A 20 (vídeo com o meu material) está feita:** o botão "Com o meu material" no canal, a aba Material (campos de arrastar por tipo, lista, "Abrir pasta"), o envio em streaming e a etapa 6M (mede e transcreve as falas pelo VoiceStudio). A 7M em diante depende das tarefas 21 a 23.
- **A 21 (motor de edição) está feita:** `motores/edicao/editar_material.py`. O OpenCV entrou no `pyproject.toml`: o botão Atualizar refaz o ambiente Python e instala sozinho. Para testar à mão: `.\.venv\Scripts\python.exe motores\edicao\editar_material.py "<pasta>" --teste`.
- **A 22 (decupagem, etapa 7M) está feita**, com a aba Decupagem e a opção de cortes verticais (no Longo).
- **A 23 (quadro-chave e montagem do material, 8M e 9M) está feita no Linux.** O vídeo com o meu material vai do envio ao pacote pelo painel. Falta conferir no pcprincipal com uma gravação sua (tarefa 19).
- **A 24 (cortes verticais e versões de gancho) está feita no Linux**: os filhos verticais de um Longo do meu material e as 3 versões de gancho de um vídeo aprovado, com o placar comparando.
- **A 25 (banco de assets do perfil) está feita no Linux**: o ícone de imagens no Estúdio abre o banco.
- **Por fazer:** 18 (Edit Labs, que precisa do Higgsfield, pago: só com a sua decisão).

## Pendências e problemas que o Wedson relatou

1. **Narração com erros e duplicações (Short 02, 08/11; Short 03, 09/11).** Tarefa 30. Causa achada em 09/11: o texto da amostra do perfil de voz "IA top" trazia palavras que a amostra não fala, e o perfil "IA" estava como English. O painel agora confere a amostra antes de narrar e narra sempre em português. Falta corrigir o texto da amostra da "IA top" no VoiceStudio e refazer as partes do Short 03 (ver a tarefa 30).
2. **A IA está engessada e a Conversa não mudava regra.** Resolvido pela tarefa 32: peça na Conversa ("toda vez faça X"). O Claude propõe a regra e ela entra só com o seu Aprovar: a do canal numa versão nova da skill do canal, a da Fábrica em `skills/fabrica-videos-dark/regras-aprovadas.md` (fora do Git). O comportamento do Claude das etapas continua vindo de:
    - `servidor/pedidos/*.md`, o pedido de cada etapa;
    - `skills/fabrica-videos-dark/SKILL.md` e as regras aprovadas ao lado dela;
    - a skill do canal, em `<canal>/skill/SKILL.md`.

   Mudar um pedido de etapa ainda é editar o arquivo e fazer o commit. Ainda não há tela para ver e tirar regras: a do canal volta pela versão anterior em `<canal>/skill/versoes/`, e a geral sai apagando a linha em `regras-aprovadas.md`.
3. **Pedido de like.** A regra está na skill (seção "Pedido de like"): uma transição falada curta logo depois do primeiro momento de valor. No mapa, o botão na tela é o elemento `curtir` do motor (tarefa 31, em `motores/mapa/PROJETO.md`). No documentário, é o campo `curtir` do projeto.json, com a palavra do like da narração.
4. **O link do canal Roma em Mapas no Placar.** O `UCWposIAGHtUgYGr7cTgX3vg` que estava na migração é do Map Extra, o canal modelo. A abertura do painel desfaz essa ligação. Cole o endereço do seu canal no Placar do canal.
5. **Short 02.** Fazer do começo ao fim pelo painel e marcar a lista da tarefa 19.
6. **Etapa 5.** Os números do dia pela API do YouTube, com a chave do perfil. Hoje a conferência antes do lote usa o yt-dlp.
7. **Qualidade do vídeo (tarefas 33 a 37, 09/11).** Feitas: a IA confere o desenho cena por cena, os desenhos novos (área, linha, lupa, corte e 71 ícones), a narração em blocos e a skill sem instrução velha no caminho. Faltam duas decisões do Wedson: rodar a etapa 4 no canal Roma em Mapas (a skill do canal) e deixar o yt-dlp usar o login do navegador para baixar o vídeo original (o YouTube pede "confirme que não é um robô" neste PC).
8. **Caminho com acento (resolvido em 09/11).** O OpenCV não abria o detector de rosto num caminho com acento (o clone em "Códigos Wedson Tavares", um usuário "José"), e o corte vertical que segue o rosto quebrava. Agora o motor de edição lê o detector pela memória; sem ele, o corte fica no centro, com aviso. Também foram corrigidos três testes que só funcionavam no Linux (a tela pelo pnpm, o Python do painel de mentira no Atualizar, o claude de mentira com shebang).
9. **Teste intermitente.** `test_contas::test_conta_que_libera_sozinha_devolve_a_etapa_para_a_fila` às vezes falha por tempo. Rodado de novo, passa.
