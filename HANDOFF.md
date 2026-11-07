# Handoff: Fábrica de Vídeos Dark e painel Tavares Editor

Documento para continuar no Claude Code (VS Code) a conversa que começou no app do Claude em 07/11/2026. Ele substitui o histórico: tudo o que foi decidido e feito até agora está aqui ou nos arquivos citados.

Próximo foco: **especificar e construir o painel Tavares Editor**. As perguntas foram respondidas em três rodadas no dia 07/11, e o resumo confirmado pelo Wedson está em `docs/decisoes.md`.

## Quem é o usuário e como ele trabalha

- Wedson, escreve em português, desenvolvedor (Node, Next, pnpm, Python, Flutter, n8n).
- Quer autonomia: decidir pelas regras e dizer no fim o que foi decidido. Perguntar só antes de publicar, gastar dinheiro, apagar arquivos ou algo sem volta.
- Nada pode rodar sozinho nem ligar com o Windows. Um agente que ligava com o Windows foi barrado; a saída combinada foi um painel que ele abre quando quer.
- Na etapa de edição e montagem: entregar o "play" (qual .bat clicar) e o bloco de comandos do PowerShell para ele colar. Ele roda.
- Vídeo tem que sair com qualidade (1080p, NVENC em qualidade alta).
- Visual com um estilo só, igual à referência. Foi o motivo de ele reprovar o Vídeo 01.
- A voz "IA" do VoiceStudio (perfil `7de80535`) é a voz dele.
- Textos e roteiros passam pela skill `humanizer`.

## Máquinas

| Máquina | Uso | Detalhes |
| --- | --- | --- |
| Windows "pcprincipal" | Produção | RTX 4070 Ti SUPER. Pasta `C:\Users\wedso\Desktop\Videos Dark Tavares`. Python 3.12 em `%LOCALAPPDATA%\Programs\Python\Python312\python.exe`, FFmpeg 9 (winget), Pillow, VoiceStudio 0.5.7, Adobe Premiere, CapCut. 134 GB livres no C:. |
| Linux (esta) | VS Code com Claude Code | Pasta `Videos`, com `Tavares Editor/`. O painel é para Windows; aqui se desenvolve. |

## Linha do tempo do projeto

1. Mineração de canais gringos novos e criação do método "Fábrica de Nichos" a partir das transcrições (8 etapas: minerar, filtrar, micropúblico, dissecar, 15 pautas, produzir lote, testar 10 a 15, escalar). Documento: `../Fábrica de Nichos — Passo a Passo.md`.
2. Canal 1, "A Bíblia e as tradições brasileiras", modelado de Detrás de las Escrituras. Documento: `../Canal 1 — A Bíblia e as tradições brasileiras.md`.
3. Vídeo 01, "Missa de 7º dia" (17,5 min): roteiro, narração com a voz IA, 60 imagens do Wikimedia, montagem com NVENC, capa, descrição com capítulos, timeline do Premiere, legendas por transcrição. Renderizou, mas **o Wedson reprovou**: não ficou parecido com a referência (mistura de gravuras, fotos e pinturas).
4. Pivô para Shorts de história, guerras, impérios e geopolítica, em desenho ilustrado. Referência de estilo que ele mandou: History In Bold (canal brasileiro, vídeos longos, ilustração de quadrinho com caricatura e cenário pintado).
5. Mineração de Shorts: canais na aba "Shorts - História em desenho" da planilha (Squire Explains, Iffy Atlas, WorldShift, Map Extra, Atlas of Power, Battles Visualized, Backfire Toons, Actually Drawn).
6. Ele escolheu **Map Extra** e pediu para fazer igual, traduzido, com animação melhor. Nasceu o Canal 2, "Roma em Mapas", com motor próprio de mapa ilustrado e o Short 01.
7. Ele pediu o humanizer (proposto como skill na conta dele; cópia em `.claude/skills/humanizer`).
8. Ele pediu a dublagem com a voz IA pelo VoiceStudio: as 18 partes foram geradas (ver Pendências).
9. Nova feature: o painel Tavares Editor. Perguntas respondidas em três rodadas (`docs/perguntas-rodada-1.md` a `-3.md`), com o resumo confirmado em `docs/decisoes.md`.

## Canal 2 — Roma em Mapas

- Pasta no Windows: `Videos Dark Tavares\Canal 2 - Roma em Mapas\`. Cópia aqui em `referencia/canal2-roma-em-mapas/`.
- `motor/mapa_shorts.py`: motor de animação (Pillow + FFmpeg). Mapa base ilustrado (Natural Earth, 3888x6091 px, 3x o zoom 1), território romano de 67 a.C. (historical-basemaps), 13 zonas do Mediterrâneo, ícones game-icons.net (CC BY 3.0) como adesivos, navios desenhados, fontes Cinzel e Montserrat, efeitos sonoros sintetizados. Renderiza em paralelo (até 8 processos), quadros JPEG e FFmpeg com NVENC; legenda palavra por palavra em amarelo; mixa voz, efeitos e música opcional com loudnorm.
- `Short 01 - Piratas/projeto.json`: 18 cenas, ~350 palavras, ~2 min. Fontes conferidas em `roteiro.md` (Plutarco, Pompeu 24 a 28; Cícero; Veleio Patérculo).
- `PAUTAS.md`: Shorts 02 a 06 (lagos de Agripa, lago Fucino, correio romano, ponte destruída, rampa de Avárico).
- Testado aqui com narração muda e com um VoiceStudio falso: ponta a ponta funciona. Prévia sem voz foi enviada ao Wedson.

## VoiceStudio (descoberto na API)

- `POST /generate` (multipart: `text`, `language=pt`, `profile_id=7de80535`) devolve WAV 24 kHz mono e cria item no histórico do app.
- `GET /history?limit=N`; `GET /audio/<id>.opus` (~70 kbps).
- `POST /v1/audio/speech` (JSON estilo OpenAI) e `POST /v1/audio/transcriptions` (multipart, `verbose_json`, `timestamp_granularities[]=word`).
- Saídas gravadas em `%APPDATA%\OmniVoice\outputs`. `/export/record` só registra a exportação.
- Fala ~170 palavras por minuto.

## Pendências

1. **Short 01**: as 18 narrações estão no histórico do VoiceStudio do Windows, IDs na ordem S01 a S18: 282bbaba, 1655dfdb, 425cbe41, 7c4fff3e, 87d69852, cd976b6c, e1952b89, d7c38eee, ed3fae21, 864b3ef5, 2b3f6d38, e05e39e5, 4d9b4d90, f4c37904, 36cf9704, 8a8e78e8, 726c135c, 616c056b. Falta levar para `Short 01 - Piratas\audio\S01.wav…S18.wav` e rodar o motor. Decisão Q19: fica para depois do painel e sai por ele, como primeiro teste.
2. **Organizar as pastas por nicho**: estrutura decidida (Q4 e Q14 em `docs/decisoes.md`), `<Nicho>\01 - <Canal>\videos\01 - <título>\`. A cópia do Roma em Mapas para o perfil do Wedson é feita pelo painel. Nada da Bíblia vai junto (Q18).
3. **Painel Tavares Editor**: decisões fechadas em `docs/decisoes.md`. Repositório privado `git@github.com:WedsonTavares/tavares-editor.git`. Envio por SSH, porque a chave daqui entra como WedsonTavares e o `gh` está na conta `tavareswedson81-hub`, sem acesso. Commits sem coautor e com confirmação antes de cada envio. Próximo passo: configurar o rastreador de tarefas (setup-matt-pocock-skills), depois especificação (to-spec), tarefas (to-tickets) e implementação (implement + tdd + code-review).

## O que o painel precisa fazer (pedido do Wedson, 07/11 16:11)

Ecossistema de agentes para produzir vídeos de ponta a ponta, num painel simples:
- escolher o nicho, o formato (Shorts, Reels ou vídeo longo) e o canal modelo, ou continuar um nicho em andamento;
- cada etapa dispara agentes ou tarefas (abre o Claude ou o terminal, faz mineração, roteiro, voz, edição);
- organiza as pastas, pega o conteúdo, cria e edita até o vídeo final;
- instalável no Windows, instalando o que faltar;
- usar as ferramentas: Edit Labs AI (github.com/paullabs/edit-labs-ai), VoiceStudio (github.com/debpalash/VoiceStudio), humanizer (github.com/blader/humanizer) e mattpocock/skills (para perguntar antes e conduzir o desenvolvimento).

Notas sobre as ferramentas:
- Edit Labs AI: plugin do Claude Code em português com 8 estilos verticais (cortes, colagem com camadas, colagem histórica, explicador Vox, documentário de arquivo, decupagem, time de motion). Exige conta paga no Higgsfield. Feito para Mac (bash + brew); no Windows depende do Git Bash e dos programas pelo winget, sem teste.
- mattpocock/skills: em `.claude/skills/` (grilling, to-spec, to-tickets, implement, tdd, code-review, codebase-design, domain-modeling, grill-with-docs, setup-matt-pocock-skills, prototype, diagnosing-bugs, handoff). Instalação oficial: `claude plugin install mattpocock-skills@claude-plugins-official`.

## Regras do YouTube a lembrar

- A partir de 01/02/2027, canal novo só de Shorts precisa de 1.000 inscritos e 20 mi de views em 90 dias (hoje são 10 mi), e a receita de Shorts exige 10 mi de views a cada 90 dias. Detalhes e fontes em `Fábrica de Nichos — Passo a Passo.md`.
- Voz clonada: marcar "conteúdo alterado ou sintético" no upload.

## Arquivos de referência neste pacote

- `referencia/ANOTACOES.md`: estado e decisões (o original fica no Windows).
- `referencia/Canais - Documentário e História Bíblica.xlsx`: planilha atualizada (Map Extra como "Iniciado").
- `referencia/canal2-roma-em-mapas/`: motor, assets, Short 01 e pautas.
- `referencia/motores/montar_video.py`: motor do Vídeo 01 (documentário com imagens do Wikimedia, NVENC, Premiere XML, legendas).
- `docs/perguntas-rodada-1.md`, `-2.md` e `-3.md`: as 27 perguntas do painel, com recomendações e respostas.
- `docs/decisoes.md`: resumo confirmado de todas as decisões; é a base da especificação.

## Skills sugeridas para a próxima sessão

- `grilling`: continuar a rodada de perguntas até não sobrar decisão aberta.
- `to-spec` e `to-tickets`: transformar as respostas em especificação e tarefas dentro de `Tavares Editor/docs/`.
- `implement`, `tdd`, `code-review`, `codebase-design`: construir o painel.
- `fabrica-videos-dark`: regras da fábrica.
- `humanizer`: qualquer roteiro ou texto que o Wedson vá publicar.
