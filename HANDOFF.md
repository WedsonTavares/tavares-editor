# Handoff: Fábrica de Vídeos Dark e painel Tavares Editor

Documento para continuar no Claude Code (VS Code) a conversa que começou no app do Claude em 07/11/2026. Ele substitui o histórico: tudo o que foi decidido e feito até agora está aqui ou nos arquivos citados.

Próximo foco: **construir o painel Tavares Editor**, tarefa por tarefa (`.scratch/tavares-editor/issues/`). As perguntas foram respondidas em cinco rodadas no dia 07/11 (`docs/perguntas-rodada-1.md` a `-5.md`). O resumo está em `docs/decisoes.md` e a especificação em `.scratch/tavares-editor/spec.md`. Como instalar, desenvolver e testar está no `README.md`.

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

1. **Short 01**: renderizado pelo Wedson em 07/11, fora do painel (`Short01_Piratas.mp4` na pasta `Videos`, 2min03s, 1080x1920), e **publicado** no canal Roma Em Mapas, criado no mesmo dia. No primeiro dia: 528 visualizações, 6,2 h de exibição e +7 inscritos. Os números e as dicas de capa do "Pergunte ao Studio" estão em `referencia/canal2-roma-em-mapas/RESULTADOS.md`.
   - A ver depois do instalador: a tarefa 10 deixou o Short sem capa (usa um quadro do vídeo). O Studio ofereceu gerar capa para o Short, então vale o painel montar uma capa 9:16 com o motor do mapa (número-chave em 2 ou 3 palavras e o medalhão do protagonista).
2. **Organizar as pastas por nicho**: estrutura decidida (Q4 e Q14 em `docs/decisoes.md`), `<Nicho>\01 - <Canal>\videos\01 - <título>\`. A cópia do Roma em Mapas para o perfil do Wedson é feita pelo painel. Nada da Bíblia vai junto (Q18).
3. **Painel Tavares Editor**: decisões fechadas em `docs/decisoes.md`. Repositório privado `git@github.com:WedsonTavares/tavares-editor.git`. Envio por SSH, porque a chave daqui entra como WedsonTavares e o `gh` está na conta `tavareswedson81-hub`, sem acesso. Commits sem coautor e com confirmação antes de cada envio.
   - Feito em 07/11:
     - rastreador local em `.scratch/`;
     - especificação e 25 tarefas;
     - **tarefa 01**: motores do mapa e do documentário em `motores/`, com progresso em JSON, quadro-chave e modo de teste isolado em `_teste/`;
     - **tarefa 02**: servidor seguro (só 127.0.0.1, token, Host e Origin), perfis, sinal de vida, a tela de editor em React, `ABRIR_PAINEL.bat` e o `README.md`;
     - 30 testes passando.
   - Rodada 4: contas do Claude em rodízio (Wedson, Wedson 81 e Dini), como o `~/.claude-contas/contas.py` do Linux.
   - Rodada 5: `CONTEXTO.md` por pasta, skill do canal, frescor da mineração e o jeito "vídeo a partir do meu material", com motor de edição próprio e banco de assets.
   - Também feitas em 07/11: **tarefa 03** (nichos e canais numerados, estilos, vozes com Ouvir) e **tarefa 04** (fila única que abre pausada, etapa de roteiro pelo Claude Code, aprovar, reprovar com comentário e refazer com versões, `CONTEXTO.md` por pasta, eventos ao vivo e log por item). As tarefas 01 a 04 passaram pela revisão em dois eixos e tiveram os achados corrigidos.
   - O painel abre no **Chrome** em modo aplicativo (pedido do Wedson), com o Edge de reserva.
   - Feitas também: **05** (perguntas do Claude na tela, com `--resume`), **06** (as três contas em rodízio no limite de uso, Abrir no terminal, Copiar pedido) e **07** (quadro-chave do mapa: o Claude escreve o projeto de cenas com a referência `motores/mapa/PROJETO.md`, o painel valida e o motor desenha três quadros). A revisão da 04 foi corrigida (cliques duplos, trava do banco, fechar parando tudo na hora, Claude só escrevendo na pasta do vídeo). 121 testes.
   - Também feitas: **08** e **09**.
     - **08**: narração no VoiceStudio com conferência automática de cada parte (transcrição contra o texto, volume e duração; refeita sozinha uma vez e, se continuar ruim, para você ouvir) e montagem com prévia e final.
     - **09**: conferência do vídeo final pelo FFmpeg (volume −14 LUFS, pico, sincronia, quadros pretos, resolução, NVENC) e o "Pedir ajuste", que narra de novo só as cenas que mudaram e remonta.
     - O caminho inteiro foi conferido pela tela com o motor de verdade: 30 s, −14,4 LUFS. A revisão das tarefas 05 e 06 foi corrigida. 156 testes.
   - Feita também: **10** (pacote de publicação: título, descrição e tags pelo Claude com o humanizer, botões de copiar e o botão que abre o Studio; o painel não envia nada). A revisão das tarefas 07 e 08 foi corrigida: transcrição sem o texto esperado, números e siglas por extenso na comparação, áudio velho detectado pelo `.meta.json`, projeto conferido contra os ícones e camadas do motor, vigia de motor parado, música da pasta `musica` do canal e versões da montagem. 179 testes.
   - Feita também: **16** (instalador do Windows e tela Programas).
     - `INSTALAR.bat` → `instalador/instalar.ps1`, que só garante o Python 3.12 → `servidor/instalador.py`, que confere os programas, pergunta "(S/N)" antes de cada winget, instala as skills, prepara `.venv` e a tela e cria o atalho com ícone. Rodar de novo só mostra o que falta.
     - O Claude Code vem pelo winget se houver pacote; sem pacote, pelo instalador oficial.
     - As skills agora vêm no repositório (`skills/`, cópia de `Videos/.claude/skills`). Cada conta do Claude do painel ganha uma junção `skills` para elas.
     - A tela Programas (botão na barra de cima) mostra as versões e instala com confirmação. Conferida no Chrome com um winget de mentira.
     - O `.bat` e o `.ps1` só podem ser conferidos no Windows (tarefa 19). Instruções da primeira vez no README (Git, `git clone`, `INSTALAR.bat`). 203 testes.
   - Revisão das tarefas 09, 10 e 16 feita e corrigida (08/11):
     - O pedido de ajuste vale uma vez só: rodar de novo, ou refazer, continua de onde parou sem pedir o mesmo ajuste ao Claude.
     - O projeto anterior vai para `versoes/` e volta se o Claude o estragar.
     - Uma parte para ouvir no meio do ajuste não libera mais o pacote sem vídeo: aprovar ali remonta.
     - A troca para a CPU na remontagem aparece na conferência, e a parte guardada leva junto o `.meta.json`.
     - "1ª" e "500" lidos no feminino passam na conferência.
     - O instalador diz quando o Claude Code vai pelo instalador oficial, confere o Git Bash e não pergunta das skills toda vez.
     - O `INSTALAR.bat` sozinho baixa o painel do GitHub, como manda a Q23.
     - O humanizer passa também nas tags.
     - 218 testes; o caminho do vídeo foi conferido de novo com o motor de verdade.
     - Ficaram como estão, por julgamento: as pastas `versoes/` e `musica/` criadas fora do módulo Estúdio, o link do Studio aberto pelo navegador, e as strings de etapa repetidas na tela.
   - Feitas em 08/11: **15** (trazer o Roma em Mapas: cartão no Estúdio, cópia conferida por hash com relatório no canal, origem intacta, Short 01 pronto com pacote e métricas, pautas 02 a 06 em `pautas.json`, resultados e regra de capa no `CONTEXTO.md` do canal) e **17** (botão Atualizar: mostra os commits novos, só avança, para com mudança local, commit só no PC ou etapa rodando; a abertura seguinte prepara bibliotecas e tela pelo `--preparar`).
     - Achado na 15: o `projeto.json` real do Short 01 não passava na validação do painel. Agora ela segue o motor (cena sem câmera continua a anterior, zoom de 0,95 a 8, seta com ponto da tela).
     - Revisão em dois eixos das tarefas 15 e 17, corrigida: migração tudo ou nada (arquivo travado não deixa pasta para trás), MP4 pelo nome, só no perfil do Wedson, canal feito à mão não é misturado, etapas pela máquina de estados e criação de pastas no módulo Estúdio; Atualizar pausa a fila depois de aplicar, Git parado vira aviso, e o servidor não roda mais a partir do `ABRIR_PAINEL.bat` (o Atualizar pode trocá-lo).
     - 253 testes. A 15 e a 17 foram conferidas no Chrome (o cartão e o Atualizar com um GitHub de mentira).
   - Feita em 08/11: **11** (chave do YouTube por perfil com guia, aba Métricas, placar do canal com "Atualizar números" que lê todos os vídeos do canal de uma vez e liga cada um pelo código do YouTube, decisão validou/não validou, proposta de skill do canal com aprovação, cota que zera à meia-noite do Pacífico). Pergunta do Wedson sobre precisão com vários canais respondida no desenho (ver a tarefa 11).
     - Revisão em dois eixos da 11, corrigida: a etapa 12 nunca roda sozinha; cada leitura guarda o código do vídeo (link trocado não mistura números); ligação pelo título só com o título publicado e sem empate; histórico de retenção e cliques; "Chave e cota do YouTube" sempre à mão; guia com um clique por linha; a chave não fica em nenhuma exceção. 289 testes.
     - Pendente pequeno: o "Copiar pedido" só existe para o roteiro; nas outras etapas do Claude o painel avisa que ainda não há pedido.
   - 08/11, primeiro uso no Windows: o INSTALAR.bat funcionou e o painel abriu no pcprincipal. Ajustes pedidos pelo Wedson e feitos:
     - Trazer o Roma em Mapas acha o Short 01 em qualquer organização (a dele é `Videos Dark Tavares\\Nicho 2 - Roma em Mapas (Shorts)\\Vídeos\\Short 01 - Piratas`); canal "Roma em Mapas" criado à mão e vazio é aproveitado; o link `youtube.com/channel/UCWposIAGHtUgYGr7cTgX3vg` é do **Map Extra** (o canal modelo), não do Roma em Mapas: a migração não liga mais o canal a ele e a abertura do painel desfaz essa ligação; o endereço do canal do Wedson entra pelo Placar.
     - Tela sob medida (monitor 2K, 2560x1440): divisórias arrastáveis entre Estúdio, Monitor, Inspetor e Fila (o tamanho fica guardado), barra de cima numa linha só, Atualizar, Programas, Contas do Claude, Chave do YouTube, Tamanho da tela e Trocar perfil dentro de Configurações; 125% de início em tela larga.
     - Ícone da claquete na janela (favicon e manifesto) e atalho que dá para fixar na barra de tarefas (aponta para o cmd.exe; o antigo é refeito na abertura).
     - Feito também (08/11): Nicho em dois caminhos e a **tarefa 12** (pesquisa dos nichos aquecidos: busca do Google por views e do yt-dlp, conferência pela API, filtro do Claude, pesquisa geral ou dentro de um nicho, guardada e vencendo em 7 dias), com a revisão em dois eixos corrigida; **apagar** nicho, canal e vídeo (Lixeira do Windows; pasta que já era sua nunca vai); o **limite semanal** do Claude agora espera em vez de falhar (o painel não reconhecia "You've hit your weekly limit"; sem conta cadastrada, o login padrão entra no rodízio), e o bloco que falhou na Fila tem Tentar de novo. 331 testes.
     - Feita em 08/11: a **Conversa no Inspetor** (tarefa 26), pedida pelo Wedson. Aba Conversa no vídeo e no canal com dois botões: "Perguntar" (o Claude só lê os arquivos do vídeo e do canal e responde) e "Pedir correção" com a escolha da etapa (a que espera aprovação é reprovada com o pedido; a já feita é refeita com ele, uma rodada só; o Pacote passou a usar o pedido). As perguntas do Claude no meio de uma etapa, as respostas e os reprovados pelo botão aparecem ali; tudo vai para o `CONTEXTO.md`. Revisão em dois eixos corrigida (ver a tarefa 26).
     - Feita em 08/11: a **tarefa 27** (começar e retomar sem confusão). O Wedson não conseguiu começar o Short 02: as pautas trazidas do Roma em Mapas não apareciam na tela, e o roteiro não enxergava os fatos delas. Agora o canal mostra "Pautas para fazer" com "Criar e começar" (o vídeo nasce com `pauta.md` e o roteiro na fila), cada vídeo diz em que etapa está, a Fila explica a situação e como retomar (clicar no bloco mostra o motivo), o aviso de fila pausada traz o Retomar, a barra mostra o nome do perfil e o Novo canal ficou enxuto.
     - Feita em 08/11: a **tarefa 28**. Antes do roteiro de um vídeo criado de uma pauta, o painel acha o original no canal modelo pelo título (yt-dlp, sem baixar vídeo) e guarda a legenda em `original.md`; o roteiro conta a mesma história (mesmos fatos, ordem, gancho, virada e fecho), com outras palavras em português; o visual fica livre dentro do estilo. Aba Original no Monitor. Pedir correção no Roteiro leva a mesma regra junto.
     - Feita em 08/11: a **tarefa 29** (pedido do Wedson: perguntas da IA durante a criação, "tudo via chat"). O Claude pergunta antes de decidir o que é do Wedson (uma rodada, até 4 perguntas, com recomendação), e as perguntas se respondem dentro da Conversa, que abre sozinha e ganha um ponto na aba.
     - 08/11, no pcprincipal: o roteiro do Short 02 caiu com "Popen() got multiple values for keyword argument 'creationflags'". O yt-dlp juntava duas opções de processo do Windows; agora elas se somam (`processos.juntar`), e erro na busca do original não derruba o roteiro. A pesquisa de nichos no Windows tinha o mesmo defeito. Pendente: o link do canal Roma em Mapas do Wedson para o Placar, e o resultado do Short 02 no pcprincipal.
     - 08/11, pedidos do Wedson na Fila: o X tira da linha do tempo o bloco que terminou ou falhou (a etapa e o log ficam); o "Acompanhar ao vivo" (no bloco que roda e no Inspetor do vídeo) abre um terminal que segue o log da etapa, agora com o texto inteiro do Claude, as buscas, as páginas lidas e as skills. O "Abrir no terminal" continua abrindo uma conversa nova do Claude na pasta.
     - 08/11: o tempo exato no player (décimo de segundo, passos de 0,1 s e "Marcar", que copia "aos 0:23.4" para o pedido de ajuste). A Fila mostra só os blocos do vídeo (ou canal) escolhido, com "Ver todos"; de cada etapa, só a rodada mais nova (a falha antiga sai quando a etapa roda de novo).
     - Feita em 08/11: a **tarefa 13**. As etapas 3 (Micropúblico), 4 (Dissecar formato: legendas dos vídeos mais vistos do canal modelo pelo yt-dlp e a skill do canal versão 1) e 5 (Pautas: confere os vídeos recentes do modelo e propõe 15 pautas para a aprovação 2, pauta por pauta, no Monitor do canal) rodam no canal, pela mesma fila. O canal ganhou a aba Etapas e o "Gerar 15 pautas novas"; a skill aparece no Monitor com o aviso dos 30 dias. Ficou para uma tarefa nova: "3 versões com ganchos diferentes" (pede três montagens).
     - Feita em 08/11: a **tarefa 14** (estilo documentário no Longo). Canal com o tipo de imagem; o Claude monta o projeto com seções, narração e imagens do Wikimedia marcadas por tipo; a trava recusa imagem de outro tipo com a lista; o motor do documentário faz capa e grade, narração, montagem 1080p, legendas e descrição com capítulos; o ajuste narra de novo só a seção que mudou.
     - 08/11: o roteiro dá para editar na tela (aba Roteiro: Editar, ou "Escrever o meu roteiro"); a regra do pedido de like entrou na skill `fabrica-videos-dark`; a aba Original veio antes do Roteiro. A tarefa 20 ficou começada (ver a tarefa).
     - **Continuação no Windows:** o Wedson vai seguir os ajustes no pcprincipal, com o Claude Code direto na pasta do painel. O guia está em `docs/continuar-no-windows.md`: ambiente, comandos, diferenças entre Linux e Windows, estado das tarefas e pendências. Pendências novas: tarefas 30 (narração com erros e duplicações), 31 (botão de like na tela) e 32 (a Conversa propõe mudança de regra).
     - 08/11, **tarefa 30** (parte do Linux): a fala repetida passou a ser avisada em quatro lugares, sem travar nada: a voz que repete palavra ou trecho (conferência da narração); a mesma fala em duas cenas ou seções (quadro-chave e ajustes, com o aviso indo junto de qualquer parada até o vídeo final); e o roteiro que repete uma linha da tabela, um parágrafo ou um trecho, com o lugar e o texto como está escrito. Do roteiro só conta a fala: a coluna Narração, sem Fontes nem "O que aparece". Os pedidos do quadro-chave e dos ajustes dizem para não repetir fala entre cenas. Falta ouvir o Short 02 no pcprincipal e confirmar a causa.
     - 08/11, **tarefa 31** (mapa): o botão de like na tela. É o elemento `curtir` do motor do mapa: uma pílula com o polegar e "CURTIR", que entra com um pop, leva um clique (fica vermelha, com som) e sai em 1,6 s, logo acima da legenda. O pedido do quadro-chave manda pôr o botão na palavra do like, e a skill aponta para ele. No documentário o botão ainda falta (ver a tarefa).
     - 08/11, **tarefa 32**: a Conversa propõe regra. Um pedido como "toda vez faça X" vira uma proposta no balão do Claude, com Aprovar e Descartar. A regra do canal entra numa versão nova da skill do canal; a da Fábrica, em `skills/fabrica-videos-dark/regras-aprovadas.md`, fora do Git, para não travar o botão Atualizar. As duas valem a partir do próximo pedido, e o Claude da Conversa segue só lendo.
     - 08/11, **tarefa 20** feita: o vídeo "Com o meu material" (botão no canal) abre na aba Material, com um campo de arrastar por tipo, a lista com a duração e "Abrir pasta". O envio vai em streaming, sem sobrescrever nada, e a etapa 6M mede tudo e transcreve as falas com o tempo de cada palavra. Próximas do material: 21 (motor de edição), 22 (decupagem), 23, 24 e 25.
     - 08/11, **tarefa 21** feita: o motor de edição (`motores/edicao/editar_material.py`, formato em `motores/edicao/ROTEIRO.md`). Cortes, legenda palavra por palavra em Montserrat Black, corte vertical que segue o rosto (OpenCV, que entrou nas dependências), zoom de ênfase, cenas de apoio ("você embaixo e a cena em cima"), música que abaixa na fala, NVENC e a timeline do Premiere. Próxima: a 22 (decupagem, a etapa 7M), que escreve o roteiro de edição.
     - 08/11, **tarefa 22** feita: a decupagem (etapa 7M). O Claude lê as transcrições e a skill do canal e escreve o roteiro de edição, conferido pelo esquema do motor; a aba Decupagem mostra os trechos com o que é dito, toca cada um no arquivo original e lista o que saiu. A legenda tem estilo por vídeo: sem pedido, o padrão; com "Pedir correção" na Decupagem, o Claude troca só naquele vídeo. Próxima: a 23 (quadro-chave e montagem do material, 8M e 9M).
     - 08/11, **tarefa 23** feita no Linux: o vídeo com o meu material vai do começo ao fim pelo painel. A 8M desenha o quadro-chave e a 9M monta (prévia e final, com a timeline do Premiere), pelo motor de edição; as etapas 10 a 12 funcionam igual ao outro jeito (o ajuste edita o roteiro de edição e remonta só o que mudou). Conferido pela tela com o motor de verdade. Falta a conferência no pcprincipal com uma gravação sua (tarefa 19).
     - 08/11, **tarefa 24, parte A**: os cortes verticais marcados na decupagem de um Longo do meu material viram vídeos filhos no mesmo canal, com o mesmo material (sem copiar) e o quadro-chave já na fila, em 1080x1920. Decisões do Wedson para a 24 em `docs/decisoes.md`. Falta a parte B (as 3 versões de gancho, depois do vídeo final aprovado, e o placar comparando as versões).
     - 08/11, **tarefa 24, parte B**: "Fazer 3 versões de gancho" no vídeo final aprovado cria 3 irmãs (com tudo pronto do original) cuja etapa 10 pede ao Claude só um gancho novo, com um ângulo diferente; o placar compara as versões. A 24 está feita no Linux; falta conferir no pcprincipal (tarefa 19).
     - 08/11, **tarefa 25** feita no Linux: o banco de assets do perfil (pasta do estúdio, "Banco de assets/"). A montagem guarda as imagens do documentário (com a licença do Wikimedia) e as fotos e músicas do meu material; o Claude do pacote etiqueta; o quadro-chave do documentário reaproveita do banco sem baixar; a janela abre pelo ícone de imagens no Estúdio. Das tarefas de desenvolvimento, falta a 18 (Edit Labs, paga, depende de decisão).
     - 09/11, **tarefa 31** completa: o botão de like também no documentário. O projeto ganha `"curtir": {"secao": ..., "em": "like"}`; o motor põe o botão (o mesmo do mapa) no instante da palavra, pela transcrição do VoiceStudio, no canto de baixo à direita, com o pop e o tique. O banco de assets (25) passou pela revisão e foi corrigido no mesmo dia. Das tarefas de desenvolvimento, só falta a 18 (Edit Labs, paga, depende de decisão).
     - 09/11, no pcprincipal, **tarefa 30, a causa**: as sobras no começo das partes do Short 03 ("utilizada por uma frota portuguesa", "zada", "pesada") vinham do perfil de voz "IA top" do VoiceStudio. O texto da amostra traz 4 palavras que a amostra não fala, inventadas pelo transcritor ao salvar o perfil, e o OmniVoice as lê no começo de cada parte. O roteiro estava limpo. O painel agora confere a amostra da voz antes de narrar e para com o aviso de como corrigir, e narra sempre em português (o perfil "IA" estava como English, e o Short 02 saiu assim). Detalhes e a prova na tarefa 30.
     - 09/11, no pcprincipal, **tarefas 33 a 37** (pedido do Wedson: "no fim o sistema deve cuspir um vídeo de boa qualidade, sincronizado, com as transições corretas, desenhos e coisas que façam sentido", com foco em mapa, abertura e fechamento; nenhuma regra sai). No Short 03 os cartões ficaram empilhados até o fim, os ícones do lago escondidos atrás deles e o lago, que era o assunto, nem apareceu.
         - **33:** o motor ganhou `--revisao` (folhas de contato de todas as cenas, com o que a conferência acusa marcado em vermelho, e `quadro-chave/revisao/relatorio.json`): painéis que se cobrem, ícones empilhados ou escondidos, legenda coberta, fora da tela, palavra de `em` que a cena não fala, régua ilegível, painel que fica por muitas cenas, tela lotada, abertura parada e fechamento sujo. No quadro-chave do mapa, a IA recebe as folhas e o relatório na mesma sessão e corrige (até 2 rodadas); o que sobrar vai junto do pedido de aprovação. Rodado no projeto real do Short 03: 58 avisos, todos reais.
         - **34:** desenhos novos no motor do mapa: `area` (lago, pântano, campo; encolhe e some), `linha` (túnel tracejado, canal, rota, com a água correndo), `lupa` (o detalhe local com escala em km, para o que o mapa base não mostra) e `corte` (a montanha vista de lado, com a água que baixa pelo túnel). 71 ícones novos do game-icons.net. A validação do painel e o PROJETO.md conhecem tudo.
         - **35:** o painel baixa o vídeo original em resolução baixa e tira um quadro por fala, em folhas (`original/folha_*.jpg`) que o roteiro e o quadro-chave mandam olhar. Neste PC o YouTube pediu login ("confirme que não é um robô"); o painel segue com a legenda. Usar o login do navegador no yt-dlp é decisão do Wedson.
         - **36:** a narração do mapa sai em blocos de até 4 cenas (entonação contínua), cortados no silêncio entre as cenas pelo tempo de cada palavra; sem emenda segura, uma a uma como antes.
         - **37:** a skill da Fábrica ganhou "Dentro do painel" e "Qualidade do vídeo"; as seções da produção manual ficaram marcadas "fora do painel", sem apagar nada.
         - Falta: rodar a etapa 4 (Dissecar o formato) no canal Roma em Mapas, que veio pela migração sem a skill do canal.
     - 09/11, pedido do Wedson no Short 03 (a voz lia "içam" como "ixam" e "itiam"): **"Trocar a frase"** em cada parte da aba Narração. A frase nova vale para a fala, para a legenda (que guarda os algarismos) e para o trecho do roteiro, sem voltar o roteiro para a aprovação; só aquela parte é narrada de novo, e o painel avisa o desenho que entrava na palavra trocada. Versões em `versoes/08-fala-<cena>-...`.
     - 09/11, **tarefa 38, o globo** (pedido do Wedson: "com cuidado e sem exageros, apenas pra dar uma imersão maior"): a Terra redonda no estilo do mapa (Natural Earth, domínio público) gira e aproxima até o lugar e mergulha no mapa sem corte. `"globo"` na cena: na abertura (a Terra inteira) e nas mudanças grandes de lugar (lugar perto afasta pouco); no máximo 3 por vídeo. A tarefa 18 (Edit Labs, paga) fica parada por decisão dele. O desenvolvimento agora é só no pcprincipal.
     - 09/11, defeito corrigido: salvar o roteiro na tela com uma etapa seguinte rodando era recusado, mas o roteiro já tinha ido para `versoes/` e a aba ficava vazia. Agora a recusa vem antes de mexer no arquivo. O roteiro do Short 03 foi copiado de volta de `versoes/06-roteiro-v0-20261109-102327`.
     - 09/11, **os erros dos Shorts 06 e 07, à prova para qualquer nicho** (pedido do Wedson: "aplique ajustes para que esses errinhos não aconteçam, de forma dinâmica, seja qual for o nicho"; "não mexa no que já funciona"). O que já entrava certo não muda.
         - Som: o pico do vídeo final fica abaixo de −1 dBTP (o 07 saiu em −0,4). O limitador agora para em −1,9 dB, com o nível automático do FFmpeg desligado, no mapa e no documentário.
         - Texto: título e faixa compridos encolhem para caber (o "PONTE DE TRAJANO · 105 D.C." encostava nas bordas).
         - Painéis: cartão, barras e lupa que entrariam vazios entram junto do primeiro conteúdo. O último número das barras e do cartão fica 1 s na tela; a barra perto do fim enche mais rápido (o "UNS 5 DIAS" nunca aparecia). A lupa e o corte terminam de sair antes de a câmera viajar.
         - Revisão (`--revisao`) com conferências novas: abertura cheia de painéis (pedido do Wedson: a abertura é o movimento e o gancho), painéis colados (a faixa 40 px acima do título da lupa), câmera parada por mais de 15 s, lupa vazia e o que vai dentro da lupa (um em cima do outro, em cima da barra de escala, cortado pela borda). Rodada em cópias dos projetos 06 e 07, acusou os erros vistos nos vídeos.
         - `pronuncia` no projeto (`{"Arles": "Árlis"}`): só a voz usa, nos dois motores; a legenda e o roteiro ficam com a grafia certa (no 06, a grafia de pronúncia foi parar no roteiro e na legenda, "ÁRLIS"). A conferência da narração compara com o que a voz deve ler, e mudar a pronúncia narra a parte de novo.
         - Pedidos à IA (roteiro, quadro-chave, revisão) e o PROJETO.md: abertura limpa, número da fala igual ao da tela, território só da época e de quem a cena fala (a camada `roma_67ac` é de 67 a.C.), 60 px entre faixa e painel, câmera mudando a cada 8 a 12 s, nomes com a grafia certa.
         - Fica para depois: mais camadas de território por época (Augusto, Trajano), do historical-basemaps.
         - A tela do Monitor responsiva (commits de 09/11) chega no painel aberto quando ele é fechado e aberto de novo: a abertura recompila a tela.
     - 09/11, **nicho de jogos e tarefa 40**. O Wedson trouxe do Cowork 20 fichas de Shorts de GTA (`Nicho 3 - Jogos/GTA/Vídeos (ranking)`, cada uma com `pauta.md` e `material/`) e uma skill pronta, e o painel não mostrava nada. A pedido dele, o que é de GTA ficou em `GTA/`, o canal é o **Missão Paralela** (vários jogos, GTA primeiro) e o vídeo 01 (a enquete, ficha 12) já tem os cartões; falta a música. Pedido: "não era para fazer parecido com o de Roma?", "colocar informação dentro do editor: onde pegar, o que fazer e por quê", e "não pode interferir em nada do que já funciona". Feito como complemento: as fichas do nicho aparecem no canal em "Fichas para fazer" com "Criar" (o vídeo sai "com o meu material", com a ficha e o material dela por link); a aba Material mostra "O que a ficha pede" (✓ e ✗, onde pegar, "Trazer da ficha"); o canal sem skill oferece "Usar esta skill" com a skill pronta achada no nicho; e o topo do vídeo diz o próximo passo. O Inspetor não mudou (pedido dele).
     - 09/11, **tarefa 41, a marca d'água**: o @ de cada canal gravado na imagem pelos três motores (`motores/marca_dagua.py`), pequeno, branco a 42% com sombra leve, no alto à esquerda ("bem discreto, para não atrapalhar os Shorts"). O painel deixa `marca-dagua.json` na pasta do vídeo antes de cada quadro-chave e montagem: o @ do link guardado no Placar, ou o nome do canal sem o link. Vale do próximo quadro-chave ou montagem em diante.
     - 09/11, **tarefa 42, a pesquisa de nichos ampla e precisa** (pedido do Wedson: "visão ampla e geral e muita precisão", 12 a 15 dias, quentes e aquecidos, perguntar se é nicho ou geral e trazer os temas). Diagnóstico: o que ela mostrava era confiável, mas enxergava pouco (8 termos, a regra de 3 vídeos com 100 mil não pegava a onda de GTA 6, e a busca do yt-dlp com "Shorts deste mês" já voltava vazia). Agora: a pergunta Geral ou Um nicho; 12 dias (até 15); 59 temas pelo yt-dlp sem cota ("desta semana, os mais vistos", conferido ao vivo); a busca paga em 8 temas; a bola de neve com o título do vídeo que estourou nos 5 canais quentes mais rápidos; quente com 10 mil views por dia ou um vídeo de 100 mil e aquecido com 2 mil por dia ou um de 20 mil; e os nichos com os temas no topo. Uma geral custa cerca de 2.400 unidades e leva de 5 a 10 minutos.
     - 09/11, **tarefa 43, o like com a inscrição e a pergunta do fim** (pedido do Wedson: "falta pedir para se inscrever e comentar"): a frase do like pede o like e a inscrição juntos; todo vídeo termina com uma pergunta para os comentários, nascida do assunto (no mapa, numa faixa na última cena); e o botão na tela ganhou o INSCREVA-SE vermelho que vira INSCRITO, ao lado do CURTIR no mapa e embaixo dele no documentário (`"inscrever": false` deixa o de antes). Regras na skill da Fábrica e nos pedidos do roteiro e do quadro-chave.
     - 09/11, **tarefa 44, os bonequinhos com movimento** (pedido do Wedson: "tá muito paradinho"): depois de entrar, os ícones do mapa e da lupa balançam de leve (uns 5 px e 3 graus), cada um no seu ritmo; `"movimento": 0` deixa parado.
   - Próximo: a tarefa 19, no pcprincipal com o Wedson: instalar pelo INSTALAR.bat, trazer o Roma em Mapas e fazer o Short 02 inteiro pelo painel. Depois, as tarefas 11 a 14 (métricas, mineração, pautas, documentário), 18 e 20 a 25.
   - Pedido do Wedson em 07/11: "a voz e a edição têm de sair perfeitas". A conferência da voz e a do vídeo nasceram desse pedido. O lançador do Windows ainda não foi conferido no pcprincipal; isso fica na tarefa 19.
   - Cuidado nos testes pela tela: pôr um `claude` de mentira no PATH (o de verdade gasta a assinatura) e a pasta do estúdio na área temporária.
   - Ambiente de desenvolvimento: `.venv` com `pip install -e ".[dev]"` e `pnpm --dir tela install`. Este Linux não tem FFmpeg, e os testes usam o do `imageio-ffmpeg`.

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
