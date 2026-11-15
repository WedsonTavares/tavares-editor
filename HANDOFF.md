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
     - 10/11, **tarefa 45, a narração refeita espera a aprovação** (pedido do Wedson: "ao refazer a narração ou parte dela, ele já avança sozinho; quero poder aprovar antes"): refazer a narração toda, uma parte ou trocar uma frase deixa a marca `narracao-refeita.json`; a narração termina como sempre e para em "esperando aprovação" com o aviso de ouvir na aba Narração. O Aprovar tira a marca e segue para a montagem. Sem refazer, nada mudou.
     - 10/11, **tarefa 46, o Short de até 1 minuto e o like falado no fim**: até 150 palavras de fala no vertical; se o roteiro passar, o painel pede uma rodada de corte ao Claude na mesma sessão e, se continuar longo, para com o aviso. O pedido falado de like e inscrição foi para o fim, com a pergunta; no meio, só o botão, sem fala e sem som (`"som": false`).
     - 10/11, **tarefa 47, o pacote com SEO, capa e título que chama**: antes do Claude, o painel pesquisa no autocompletar do YouTube (Brasil) o que se digita sobre o assunto, e, com chave e cota sobrando, os títulos mais vistos do tema (`seo.json`). O pedido trata título e capa como embalagem: gancho com a busca principal no começo, 2 alternativos, descrição e tags com as buscas reais e o nome do canal, palavras-chave, comentário fixado com a pergunta do fim e a capa. No mapa, o motor desenha a cena sem legenda (`--capa`) e o painel escreve o texto (`capa.jpg`, 1080x1920, a palavra forte em amarelo); no meu material, um quadro do vídeo final. A aba Pacote mostra tudo com o Copiar.
     - 10/11, **tarefa 48, o cenário com variedade** (pedido do Wedson: "muito repetitivo, só um mapinha; juntar umas cores, melhorar as animações, pode buscar fotos na internet, sem perder o centro"): a `luz` da cena muda as cores do mapa com o clima (noite, fogo, ouro, frio, antigo, tempestade, guerra), com troca suave; o `ambiente` põe partículas (brasas, neve, chuva, poeira, fumaça); a `foto` do Wikimedia Commons entra num quadro de papel com zoom lento, no tom do mapa (até 3, licença livre conferida, crédito na descrição); e o `impacto` treme o mapa e pisca na palavra. A regra "nada de fotos" mudou a pedido dele: foto só no painel. Vale do próximo quadro-chave em diante.
     - 10/11, **tarefa 49, o painel protegido do Claude que ele mesmo roda e abre** (o Atualizar travou porque, na madrugada, o terminal do Claude aberto pela pasta do vídeo 11 editou um pedido do painel instalado, depois de o quadro-chave falhar por tentar um script; pedido do Wedson: "não deixe acontecer de novo, deixe tudo liso"). As etapas nem veem o Bash e o PowerShell; o painel confere se o Claude carregou o humanizer no roteiro, no corte do Short e no pacote, e pede de novo se não (só 11 de 41 rodadas carregavam); o terminal aberto pelo painel só escreve na pasta dele e não edita o painel nem os dados; cada conta ganha as regras do painel no CLAUDE.md dela; e o Atualizar guarda a mudança feita no PC (em `mudancas-guardadas/` da pasta de dados) e segue, em vez de travar. O aviso que o terminal tinha escrito foi para a versão oficial.
     - 10/11, **tarefa 50, três capas e a mídia atualizada**: a aba Narração tocava o áudio antigo da parte refeita (mesmo endereço, cópia do navegador) e agora toca o novo (a versão do arquivo vai no endereço); a capa não aparecia no Pacote porque a imagem ia sem o token; a base da capa agora é o momento mais cheio da cena, sem os textos do vídeo, com o texto da capa em linhas equilibradas; e o pacote traz três capas (número, pergunta, conflito), com "Usar esta" para escolher a que vira o `capa.jpg`.
     - 10/11, **tarefa 51, a embalagem antes do roteiro** (pedido do Wedson: "o título tem de ser extremamente impactante, é a embalagem"): a pesquisa de palavras-chave saiu do pacote para antes do roteiro e parte dos nomes da pauta ("panteão roma", e não "roma ergueu"); o roteiro decide a palavra-chave (o nome exato que se busca) e o título magnético numa seção "## Embalagem", e a primeira fala diz a palavra-chave nos três primeiros segundos (o painel confere e pede o ajuste uma vez); o pacote reaproveita a pesquisa, lapida o título e fecha a descrição com três hashtags do assunto. As pautas novas já vêm com o nome buscado e ganchos variados.
     - 10/11, **tarefa 52, a foto em cor que demonstra o fato** (pedido do Wedson: "nada de fotos muito antigas; demonstrações do fato narrado"): o painel "foto" sai em cor por padrão (o sépia só quando a cena pede a gravura), e a referência, o quadro-chave, a revisão e a skill mandam a foto mostrar exatamente o que a fala conta naquele momento (a foto atual do lugar ou da peça, ou a reconstrução), entrando na palavra e com a legenda do fato.
     - 10/11, **tarefa 53, o visual satélite do mapa** (o Wedson mandou uma imagem do Brasil em satélite: "quero o globo com esse nível no começo; moderno no Short todo; não esqueça o globo animado"): com o canal no visual satélite, o globo da abertura é a Terra da NASA girando no espaço (atmosfera e estrelas) e mergulha num mapa de satélite do mundo inteiro, com as fronteiras finas de países e estados; o `destaque` contorna um país ou estado em branco com brilho. Dados de domínio público (NASA Blue Marble e Natural Earth) em `motores/mapa/assets/satelite/`, feitos por `scripts/gerar_satelite.py`. O pergaminho continua igual.
     - 10/11, **tarefa 54, as regras sem conflito** (pedido do Wedson: "não quero que entre em conflito para a IA errar"): a skill do Roma em Mapas (v1, de 09/11) ainda pedia o like falado no meio, 250 a 320 palavras e o título "Como Roma..."; foi para a v2 pelo painel (v1 em `skill/versoes/`). A skill da Fábrica ganhou a ordem de precedência e perdeu as partes velhas; o pedido avisa que, se a skill do canal divergir, vale a Fábrica; e `test_regras_sem_conflito.py` barra regra velha de volta e elemento novo sem documentação. A pasta "Nicho 2 - Roma em Mapas (Shorts)" (a origem da migração) foi para a Lixeira, depois de a arte do canal no YouTube ir para `01 - Roma em Mapas/Canal no YouTube/`.
     - 10/11, **tarefa 55, cada vídeo do zero** (o Short 16 saiu no formato antigo; o Wedson: "a cada vídeo novo a IA pega o contexto antigo ou começa do zero? Se pegar contexto de outros vídeos, não"): o pergaminho veio do canal sem o visual satélite marcado (ligado no banco, a pedido dele; volta pela aba Áreas). Os pedidos dos vídeos levavam o diário do canal (15 KB desde 08/11, com o like depois da virada, 150 a 315 palavras, "Como Roma..." e a capa do mapa ilustrado) e o roteiro de outro vídeo; agora levam só a skill do canal e as regras aprovadas (o diário fica para a etapa 12). A IA deixou a foto de fora "por não confirmar o nome": o pedido pede de 1 a 3 e diz que o painel confere, e o projeto recusado volta para ela corrigir na mesma sessão (até 2 vezes) em vez de derrubar a etapa.
     - 10/11, **tarefa 56, o esquema** (o Short 17, do Coliseu: "senti falta de ilustrações animadas nas explicações; a partir do segundo 5, ilustrações bonitinhas de como funcionava"): a explicação tinha ficado em título, cartão e texto sobre o mapa da Itália. O elemento `esquema` desenha o funcionamento (a planta com as 80 portas surgindo uma a uma, o ingresso que leva ao setor, o público saindo pelos corredores), com as partes entrando na palavra e os fluxos andando. O pedido e a skill mandam desenhar cada passo depois do gancho, e a conferência acusa a cena do meio só com texto.
     - 10/11, **tarefa 57, as palavras do nicho no SEO** ("tem que adicionar palavras-chave do nicho, de uma forma mais ampla; não quero que mude a estrutura"): a pesquisa busca também o nome do canal e do nicho, e a frase do canal na descrição e as últimas tags levam de 3 a 5 buscas amplas do nicho. A pesquisa do assunto perdeu o ruído do Short 17 ("cada" como semente, a régua e as fontes, o Coliseu no fim da fila).
     - 11/11, **tarefa 58, a duração do Short por canal** (o canal novo Lupa no Mapa, no nicho Curiosidades do mundo em mapas, modela o GeoGlobeTales, de 63 a 127 s; o Wedson aprovou uns 90 s para ele): o canal vertical escolhe 1 minuto (o padrão, 150 palavras de fala) ou 1 minuto e meio (225), no Inspetor, aba Canal. O pedido do roteiro, a rodada de corte e o aviso dizem o limite do canal.
     - 11/11, **tarefa 59, o visual Atlas** ("já temos o modo pergaminho e o satélite; qual o nome do novo? Vai ter opção no seletor?"; e o Roma em Mapas não pode mudar): o terceiro visual do canal, o satélite com os países pintados do GeoGlobeTales, para o Lupa no Mapa. O `pintar` enche o país ou o estado de cor sólida com o nome por cima, troca a cor na palavra, espalha a tinta a partir de um ponto e respeita os buracos (o Lesoto). Só vale no Atlas: no satélite e no pergaminho a validação recusa, e o texto do satélite que vai para a IA não mudou.
     - 11/11, **tarefa 60, os textos do Atlas** (estudados quadro a quadro em três Shorts do GeoGlobeTales): a legenda pequena e branca deles, o ano grande em letra moderna, a etiqueta de duas cores ("27 anos" / "andando"), o alfinete com bandeira (237 bandeiras de domínio público) e o texto que segue a linha. Tudo só no Atlas.
     - 11/11, **tarefa 61a, a figurinha e o retrato do Atlas**: a pessoa ou o objeto recortado com contorno branco (com nome, seta desenhada à mão e balão de fala; em tela cheia, a pessoa destacada na própria foto) e o retrato no hexágono que entra grande, encolhe até o lugar e anda pela rota. O motor lê o recorte de figurinhas/registro.json; o painel vai preparar as imagens na 61b (Commons ou ComfyUI, recortadas pelo BiRefNet).
     - 11/11, **correção do quadro-chave do vídeo 01 do Lupa no Mapa** ("falhou... corrija a ponto de que não prejudique mais futuramente"): o título com emoji (🚶🌍) foi para a pasta, e no Windows a saída do motor usava o cp1252, que não tem emoji; o motor caiu no fim da revisão, depois dos 38 quadros. Agora o painel manda os três motores escreverem em UTF-8, cada motor se garante sozinho, a pasta nova não leva emoji (o título continua com ele) e o pintar, o destaque e a bandeira aceitam o nome do Brasil e o inglês ("Irã", "EUA", "Alaska", em assets/satelite/apelidos.json), com os parecidos no erro.
     - 11/11, **tarefa 61b, de onde vêm as figurinhas**: antes do motor, o painel traz a foto do Commons (nome e licença conferidos) ou desenha o pedido em inglês no ComfyUI do D: (FLUX.1 schnell) e recorta (BiRefNet), em figurinhas/registro.json. Ele liga o ComfyUI só para isso e desliga no fim. Com menos de 20 GB de memória livre, nem liga, e a etapa para com o aviso para o Wedson (a IA não troca a figurinha por ícone escondido). Os créditos das fotos vão para a descrição. A paginação do C: ficou de 16 a 40 GB, depois que o FLUX caiu com 12 GB livres e levou outros programas junto (vale depois de reiniciar).
     - 11/11, **a narração sem o som solto** ("a narração está bugada, aparece um áudio estranho no começo"): a voz às vezes solta meio segundo de som antes da primeira palavra (o "1" de S01 e S06 e o "Um" de S04 do vídeo 01 do Lupa no Mapa). O motor acha a primeira palavra do texto pela transcrição e corta o que vem antes, no lote e na cena narrada sozinha; se a primeira palavra não está entre as 3 primeiras ouvidas, não corta nada. Vale para os três canais.
     - 11/11, **a câmera do Atlas** (tarefa 62, antes do resto): a linha com `seguir` leva a câmera junto com a ponta, e a viagem entre cenas demora conforme a distância e se afasta no meio; mais de 45 graus vai pelo globo sozinha. Só no Atlas.
     - 11/11, **o ritmo e os painéis do Atlas** (tarefa 62; "os vídeos deles têm muitas animações, várias variações, fluidez"): a conferência do desenho acusa o trecho de mais de 2,5 s sem nada novo, e os painéis saem como cartão branco com letra moderna (o pergaminho e o medalhão viram cartão e retrato). Só no Atlas.
     - 11/11, **o brilho do Atlas** (tarefa 62): `brilho` (a cor do halo) no pintar, no ícone e na linha, com `pulsar`; a região acende como o Darién do GeoGlobeTales. Só no Atlas.
     - 11/11, **o país que muda de lugar** (tarefa 62): o evento `mover` do pintar solta o país e o leva até outro ponto, girando se pedir, no tamanho real em km no lugar novo (o Chile de Londres a Bagdá do GeoGlobeTales). Só no Atlas.
     - 11/11, **as transições do Atlas** (tarefa 62, fechada): o cartão 3D (a cena começa com o mapa deitado sobre a planta azul e se endireita) e o mergulho (o borrão do zoom quando a câmera aproxima rápido). A neblina já existia (luz, ambiente e escurecer) e só entrou no pedido. Só no Atlas.
     - 11/11, **a trava de memória do FLUX ficou dinâmica** ("20 GB é muita coisa... usar a memória disponível de forma dinâmica"): com o VoiceStudio aberto sobravam 15,2 GB e ela recusava, mas a paginação do C: ainda podia crescer até 40 GB. Agora ela soma o que a paginação pode crescer (o máximo do registro, sem passar do espaço livre no disco menos 2 GB). O VoiceStudio chega a reservar 10 GB depois das narrações e só devolve quando é fechado.
     - 11/11, **tarefa 64, os arquivos mortos da montagem** ("parece que gera dois vídeos... não ficar pegando espaço com arquivos mortos"): o vídeo 03 do Roma tinha 672 MB, e só 144 eram o final. Pronto o vídeo final, o painel apaga a prévia, os quadros e o áudio montado do mapa (`_render`), o vídeo sem áudio e a narração colada do documentário e, em versoes/, as prévias e os vídeos mais velhos que o último guardado (escolha do Wedson: fica só a última cópia). Os clipes das cenas e os trechos do meu material ficam. Os três estilos (`servidor/sobras.py`). A limpeza do que já existia, aprovada por ele, tirou 4,5 GB do estúdio.
     - 11/11, **tarefa 65, a câmera entre as cenas do Atlas e o Karl na abertura** (o vídeo 01 do Lupa no Mapa, refeito: "a foto não aparece na hora que menciona o nome" e "ele joga para um lado, depois joga para o outro"): a linha seguida que passava da cena fazia o globo da cena seguinte sair de onde a câmera estava antes (a Patagônia, a América Central) e o zoom dela nunca acontecia; agora a viagem sai do fim da rota quando a linha acaba. A linha que começava com o globo girando se desenhava escondida (a Sibéria ao Irã); agora espera o globo, que pousa no começo dela, e o globo da linha de data é curto. A figurinha presa na tela aparece por cima do globo. A rota é uma só (no pedido do Atlas e no PROJETO.md). Só no Atlas.
     - 11/11, **tarefa 66, o modelo e o esforço do Claude** ("use sempre o Opus 5.5, e xhigh nas etapas que decidem a qualidade; médio nas simples; precisa ter um registro para ele não ficar perdendo qualidade"): o painel chamava o `claude -p` sem modelo nem esforço, e cada conta usava o padrão dela (hoje, uma etapa saiu no Sonnet 5.5; o esforço era o médio em tudo). Agora toda chamada leva `--model claude-opus-5-5` e o `--effort` da etapa (xhigh no micropúblico, formato, pautas, roteiro, quadro-chave, decupagem, ajustes e métricas; medium no resto). O log da etapa diz "Usando a conta X do Claude (Opus 5.5, esforço xhigh)" e avisa se outro modelo responder. Vale para os três estilos.
     - 11/11, **tarefa 67, o som do vídeo, parte 1** ("a gente não tá cuidando muito bem do áudio... estão bem repetitivos"): o vídeo do Karl tinha 118 efeitos em 81 s, quase todos o mesmo whoosh e o mesmo pop, 33 colados, e nenhuma música (as pastas `musica` dos canais estão vazias); os Shorts do GeoGlobeTales têm trilha suave do começo ao fim. Agora a música abaixa quando a voz fala, cada vídeo leva a faixa seguinte do canal e, no Atlas, os efeitos colados viram um só e cada repetição sai num tom diferente. Falta o Wedson pôr as faixas da Biblioteca de Áudio do YouTube e aprovar os sons novos (issue 67).
     - 11/11, **tarefa 67, parte 2, os sons do Atlas** (o Wedson aprovou de ouvido a pasta de amostras: "deve ser usado com cuidado, na hora certa, no local certo e no jeito certo"): o GeoGlobeTales, medido efeito por efeito, usa 69% de cliques curtos e whoosh só na câmera; o nosso tinha whoosh em toda linha. Agora, no Atlas, o motor escolhe o som de cada momento entre 21 sons livres (Kenney CC0 e gerados), em `assets/sfx/atlas`: o clique no que aparece, o ding no alfinete com bandeira, o boom no perigo vermelho, o whoosh na viagem da câmera (para o lado em que ela vai), o riser no mergulho e silêncio na linha. O Roma em Mapas não muda.
     - 12/11, **os sons em todos** ("esses efeitos de som estão em todos os nichos? Se não tiver nos outros, adicione, com cuidado"): os sons do Atlas passam a valer no satélite e no pergaminho (o Roma em Mapas), e o ajuste sutil de câmera fica em silêncio; no documentário, a música abaixa sob a voz e o curtir entra com o clique novo. O meu material já abaixava a música.
     - 11/11, **a aba Pacote do Monitor quebrava** ("a responsividade bugou de novo... é só o pacote"): a descrição leva links de 84 a 175 caracteres sem espaço (os créditos das fotos e as fontes) e o campo esticava além do Monitor. Agora o texto quebra em qualquer ponto e os campos encolhem.
     - 11/11, **tarefa 68, os navios do Atlas** (no vídeo do El Niño, "uns navios branquinhos de recorte"; "poderia colocar uns naviozinhos legais, inclusive as animações dos navios se movimentando"): no Atlas, o ícone de barco vira um navio desenhado no estilo das figurinhas (caravela, cargueiro, pesqueiro ou veleiro, gerados no ComfyUI), que anda virado para o lado em que vai, com uma esteira em V. O Roma em Mapas não muda.
     - 12/11, **tarefa 69, o fim e a abertura do Short, e as métricas** (depois da análise dos dois canais pela IA do YouTube; "otimizar com base em evidências"). Os nossos números mostram a diferença:
       - os Roma 01 a 09, que terminam no fecho, seguraram de 64 a 70%;
       - o Karl, que pede o like no fim, segurou 52,5%.

       O que mudou:
       - o Short termina seco no fecho, e a pergunta vai para o comentário fixado (linha nova na Embalagem). O vídeo longo não muda;
       - a primeira fala é o título, palavra por palavra;
       - o Pacote lembra de publicar o título sem hashtag;
       - as pautas pedem variações dos vídeos que mais pegaram no nosso canal;
       - a aba Métricas guarda o visto x deslizado e as views engajadas;
       - o Placar mostra como cada vídeo abre e termina;
       - skills dos canais: Lupa v2, Roma v3.
     - 12/11, **tarefa 70, a janela da atualização** ("pede duas vezes para fechar"; "uma barrinha verde de carregamento, só para não ficar o prompt aparecendo"). Depois de aplicar, "Fechar o painel agora" fecha direto. Na abertura seguinte, o preparo aparece numa janela do Windows com a barra verde e o passo de agora. A saída do pip e do pnpm vai para `.venv/ultima-preparacao.log`, e o console é minimizado.
     - 12/11, **tarefa 71, o roteiro que prende** (depois do vídeo 23: "gancho, CTA, desenvolver bem, uma questão no início... o fechamento e a amarração"; "cada trecho pensado na ordem e na sincronia"). O que mudou:
       - o título é pergunta, e a segunda fala dá a tensão;
       - todo número da solução é preparado antes;
       - cada linha é uma cena com o que mostrar;
       - o fecho responde à pergunta do começo;
       - o roteiro se relê antes de ser entregue;
       - o CTA é o botão de curtir com som (pop, clique e ding), sem fala;
       - skills dos canais: Roma v4, Lupa v3.
     - 12/11, **tarefa 72, o visual e a duração de um vídeo só** ("escolher na hora de criar ou refazer, em vez de tudo pelo canal"). O vídeo pode ter visual (pergaminho, satélite ou Atlas) e duração (1 min ou 1 min e meio) próprios. Vazio é o padrão do canal.
       - Ao criar, o bloco "Próximo vídeo" na lista do canal.
       - Ao refazer, a janelinha do Refazer no Roteiro e no Quadro-chave.
       - O canal e os vídeos prontos não mudam.
     - 12/11, **tarefa 73, a legenda do Atlas** ("está bem magrinha... o efeito amarelo nas palavras, igual no Roma"):
       - letra grossa (Montserrat ExtraBold 58), com contorno escuro;
       - a palavra da vez em amarelo;
       - continua sem caixa alta e no mesmo lugar;
       - o pergaminho e o satélite não mudam.
     - 12/11, **tarefa 74, o volume da música** ("não roubar a narração e os efeitos"; "as plataformas às vezes deixam o som mais alto ou mais baixo"):
       - o motor do mapa mede a faixa e a põe em −30 LUFS antes de ela abaixar sob a voz, ficando uns 26 dB abaixo da voz, qualquer que seja a faixa;
       - o vídeo continua em −15 LUFS, com pico abaixo de −1 dBTP;
       - a faixa que o Wedson pôs no Lupa veio de áudio convertido de vídeo ("dash"): confirmar a origem antes de publicar.
     - 12/11, **tarefa 75, o custo da IA de cada vídeo** ("precificar cada vídeo x retorno"):
       - cada chamada do Claude anota tokens, custo equivalente (US$), tempo e voltas em `uso-da-ia.json`, na pasta do vídeo, por etapa;
       - a aba Métricas mostra o total por etapa, e o Placar ganha a coluna "Custo IA";
       - o Fable custaria o dobro e não seria mais rápido.
     - 12/11, **tarefa 76, o laço no fim do Short** ("que o final encaixe com o começo e a pessoa nem perceba que reiniciou"):
       - o roteiro termina no fecho e numa ponte curta, em dois-pontos, que a primeira fala (o título) completa;
       - a última cena volta à câmera e ao título da S01;
       - o painel marca `laco` no projeto do Short, e o motor acaba 0,35 s depois da última palavra, funde os últimos 0,4 s no primeiro quadro e emenda a música;
       - a revisão do desenho passa a conferir o rótulo na palavra que nomeia (o "mar frio" do El Niño);
       - skills dos canais: Roma v5, Lupa v4.
     - 12/11, **tarefa 77, as quedas** (o quadro-chave do vídeo 04 do Lupa caiu duas vezes sem internet; "fechar sem querer ou queda de energia"):
       - quando a internet cai, o painel espera 30, 60, 120 e 240 s e continua a mesma conversa do Claude;
       - a conversa fica anotada assim que começa, e o painel que fechou ou a luz que caiu continuam de onde pararam na próxima abertura.
     - 13/11, **tarefa 78, reabrir depois do Atualizar** ("sempre que atualizar, abra de novo sozinho"):
       - depois de aplicar, o painel fecha e um ajudante solto (`servidor/reabrir.py`) espera o servidor antigo sair e abre o `ABRIR_PAINEL.bat`;
       - não reinicia com etapa rodando.
     - 13/11, **tarefa 79, o cartão 3D vira o globo** ("vira um retângulo, como se fosse uma capa"; "ao invés dele, o globo continua girando"): no Atlas, a cena com `cartao_3d` entra pela volta no globo, com a Terra inteira. O pedido do Atlas não sugere mais o cartão.
     - 13/11, **tarefa 80, as figurinhas no mesmo estilo** ("sempre que for usar, ache um legal pra não ficar fora de faixa"):
       - o objeto citado na fala vira figurinha 3D (com `riscar` para o que falta), e o ícone fica para marcar o mapa;
       - o painel acrescenta o mesmo acabamento a todo desenho;
       - limite de 12 desenhos diferentes.
     - 13/11, **tarefa 81, as emoções dos bonequinhos** ("raiva, choro, joinha, alegria"; "sem exagero, o suficiente para dar emoção"):
       - a figurinha aceita `emocao` (raiva, choro, alegria, joinha, susto, duvida) na palavra de `emocao_em`;
       - a cara vem do desenho (o `gerar` muda só a expressão); o motor mexe de leve e põe um efeito pequeno (💢, lágrima, brilhos, mãozinha, "!", "?") que some em 1,8 s;
       - o pedido do Atlas pede no máximo uma por cena, só onde a fala pede.
     - 13/11, **tarefa 82, o post das 18h** ("posto o vídeo às 11 e às 18 crio um post ou enquete, pra chamar pro vídeo das 11 de novo"):
       - o pacote de todos os canais traz o post: um teste do YouTube (ou uma enquete) com a pergunta do vídeo e a palavra-chave, nos limites da ajuda do YouTube;
       - o post errado volta ao Claude uma vez e nunca barra o pacote;
       - a aba Pacote mostra o passo a passo: o vídeo programado às 11:00 e o post às 18:00.
     - 13/11, **tarefa 83, o laço que encaixa** (o El Niño v3: o título piscava na emenda e a batida de abertura da música tocava a cada volta):
       - no laço, o título da abertura já está no primeiro quadro, sem entrar nem fazer som;
       - a música começa depois do silêncio e da batida de abertura da faixa e, no fim, se funde nela mesma.
     - 13/11, **tarefa 84, a busca do dia** ("um botão na frente do nome do canal que traz os vídeos mais quentes do momento, numa pesquisa rigorosa e verificada"):
       - o botão "Busca do dia" na página do canal coleta pela YouTube Data API o que foi postado nas últimas 48 horas no nicho, mede as views por hora e junta as hashtags, em duas listas: lá fora e no Brasil;
       - o Claude (esforço máximo) pesquisa e confere os fatos e escreve até 3 pautas, e o painel tira a sem fonte e a que repete o que o canal já tem;
       - as pautas entram em "Pautas para aprovar" com o selo "do dia", sem apagar as que esperavam, e seguem o fluxo de sempre;
       - a página do YouTube (o yt-dlp) não filtra mais por data: até o "Shorts desta semana" da etapa 5 volta vazio (só registrado, não mexido).
     - 13/11, **tarefa 85, a ficha de SEO do canal** (o estudo SEO-YouTube-Lupa-no-Mapa-Completo.md: "replicar a estratégia e o modo de pensar para outros nichos"):
       - cada canal tem seo-do-canal.json, com a frase do canal e a linha de inscrição iguais em todo vídeo, as tags fixas, os pilares (playlist e tag) e a categoria e o idioma do envio;
       - o primeiro pacote de um canal sem ficha a cria, e os seguintes seguem ela, com a descrição na ordem do estudo e as hashtags na última linha;
       - o pacote fora da ficha volta ao Claude uma vez e nunca é barrado; a ficha do Lupa no Mapa já está gravada com os valores do estudo.
     - 13/11, **tarefa 86, o tempo de criação** ("além do custo do vídeo e dos tokens, coloque o tempo de criação dele"):
       - o tempo sai dos logs das etapas, e os vídeos já feitos também o ganham;
       - duas medidas: o trabalho (a soma das rodadas) e do começo ao fim (com as aprovações);
       - aparece na aba Métricas (por etapa) e na coluna "Tempo" do Placar.
     - 13/11, **tarefa 87, o Atlas 2.0, passo 1** (a vistoria do Short de referência: "o nosso, às vezes, o mapa gira, mas ele engloba uma foto"; "não pode se perder nada do que tem o outro"):
       - o visual `atlas2` é o Atlas inteiro num globo só, escolhido no seletor do canal ou do vídeo, e nenhum canal muda sozinho;
       - o zoom vira o raio do globo, e o que é preso no mapa gira com ele na viagem, sem a troca de imagem;
       - tudo do Atlas vale nele (elementos, legenda, sons, laço, crédito, ficha, post);
       - o render demora cerca do dobro;
       - faltavam os passos 2 a 6; vieram nas tarefas 88 a 92.
     - 13/11, **tarefas 88 a 92, o Atlas 2.0, passos 2 a 6** ("pode fazer, tá? Só no 2.0"):
       - 88, as pausas: a câmera chega e fica, e a viagem sai entre as revelações (no El Niño, de 46 para 24 entradas com a câmera andando);
       - 89, seis animações novas, só no 2.0: o contador, o selo, o contorno, o carimbo, a miniatura (a régua brasileira) e o anel;
       - 90, o título do gancho entra palavra por palavra com a voz, e o nome do país vem com a bandeira dentro das letras;
       - 91, a voz começa no primeiro quadro, a música fica 3 dB mais baixa e o clique toca no máximo a cada 1,2 s (no El Niño, de 82 para 50 efeitos);
       - 92, 60 qps: a conferência do vídeo final espera os quadros do projeto, e o globo ficou mais rápido (a câmera parada reaproveita o globo; o OpenCV amostra o satélite); o El Niño inteiro monta em 4,8 min e passa na conferência;
       - o Atlas, o satélite e o pergaminho não mudaram.
     - 13/11, **tarefa 93, o tranquinho e o som do Atlas 2.0** ("um levezinho bem pequeno quando ele gira o mapa"; "o som tá bem baixinho"):
       - o globo pulava 5% de tamanho ao começar e pousar (o zoom 0,95 do projeto contra o mínimo de 1 da câmera), e a volta do laço saía antes de a câmera chegar; os dois foram corrigidos no 2.0;
       - no 2.0, a voz ficou 1 dB acima, e a música 2 dB acima, voltando em 0,2 s nas pausas (no El Niño, +3,3 dB sob a voz e +6,3 dB nas pausas, com o total em −13,7 LUFS).
     - 13/11, **tarefa 94, as regras da referência e o que faltava do modelo da Bolívia** ("consegue aplicar essas regras? Complementando as antigas, sem conflitos"):
       - o roteiro do 2.0 ganha a frase-guia, a pergunta que religa a cada 15 a 20 s e a régua brasileira nos números grandes, depois das regras de sempre e sem trocar nenhuma;
       - o quadro-chave liga isso ao desenho (o contorno, a tela limpa com a dúvida, o contador e a miniatura);
       - no 2.0, de perto, o satélite aparece por dentro do país pintado, e o título do ano aceita o complemento embaixo;
       - o pedido de like novo (os ícones 3D do Fluent Emoji, MIT) esperava o Wedson escolher um dos três modelos.
     - 13/11, **tarefa 95, o like do Atlas 2.0** ("o pedido de like via emoji ali tá feio"; dos três modelos, "eu gostei mais do estilo 3"):
       - no 2.0, o `curtir` vira os botões redondos do aplicativo, na lateral direita, com o polegar, o sino e a mãozinha 3D (assets/curtir_3d, Fluent Emoji, MIT);
       - a mãozinha toca um e depois o outro: o círculo fica vermelho com uma onda, o polegar pula com o "+1" e o sino toca; nos outros visuais, o botão é o de sempre.
     - 13/11, **tarefa 96, manter como está** (o vídeo 05 do Lupa: "falei para não mexer [...] e rodou tudo de novo"):
       - a Conversa não chega às etapas, e com pergunta pendente o Aprovar não valia: responder era o único jeito de destravar, e toda resposta roda a etapa de novo;
       - agora, a etapa parada com perguntas que já tem o resultado pronto (no Ajustes, o vídeo final) tem "Manter como está e aprovar", no cartão da etapa e no formulário das perguntas: as perguntas ficam descartadas, nada roda, e a etapa é aprovada;
       - a Conversa indica esse botão quando o Wedson diz para não mexer.
     - 13/11, **o 3.0, o vídeo longo deitado** ("avance pra versão 3.0 dos vídeos deitados [...] n deve mexer no que já tá bom"):
       - a pesquisa dos canais de vídeo longo do nicho está nas issues 97 a 101. O modelo de formato é o longo do Isso Virou História: 13 min, um capítulo por minuto, abre na cena e vira contra o título. O Capital Financeiro é o mais parecido com o Lupa: 409 mil views por vídeo, metade mapa pintado e metade foto de época;
       - tarefa 97: os quadros de controle. O teste monta um Short em cada visual com o motor de agora e com o de antes do 3.0 (o commit fa5f332, tirado do Git) e exige os quadros idênticos, pixel por pixel;
       - tarefa 98: o motor deitado (`"formato": "deitado"`, só no Atlas 2.0), em 1920x1080, com o título no alto, a legenda no pé, o like na lateral e a foto de época em tela cheia. O formato é do painel: no Short, o que o Claude escrever sai;
       - tarefa 99: os takes no motor. O take começa na câmera em que o anterior parou (`camera_inicial`), termina com o mapa limpo (`fim_limpo`) e mostra o título de cada capítulo no alto, à esquerda. A junção (`motores/mapa/juntar.py`) emenda os takes codificando a imagem uma vez só, põe a música contínua por cima e mede cada emenda (`emendas.json`) e os tempos dos capítulos (`capitulos.json`);
       - 14/11, tarefa 100: o formato Longo no painel, take a take ("fiz o bloco um e vejo se fica bom [...] bloco um sem defeitos avança pro 2"):
         - no canal de mapa, o próximo vídeo escolhe o formato: Short (o padrão) ou Longo, deitado e no Atlas 2.0. O roteiro do longo vem em takes e capítulos (`### Take 1`, `#### Capítulo 1: nome`), no molde do Isso Virou História, e o painel confere a forma;
         - aprovar o roteiro cria os takes como vídeos filhos (`takes/01`…, "take 1" na lista). Só o Take 1 começa; cada take passa pelo quadro-chave, pela narração e pelo "Ajustes e vídeo final", e aprovado libera o seguinte na câmera em que parou. O take não leva música, pacote nem métricas, e fica fora do placar;
         - o quadro-chave do take sai deitado, a 30 quadros por segundo, com os capítulos do take (o número e o nome vêm do roteiro; o Claude escolhe a cena) e o pedido explica o take. O Short recebe o pedido de sempre;
         - com todos os takes aprovados, a montagem do longo é a junção, com a música do canal. O "Ajustes e vídeo final" do longo confere o vídeo inteiro e mostra a emenda que aparece, com o tempo e os takes; o ajuste é pedido no take, e o take aprovado de novo junta tudo outra vez sem refazer o seguinte;
         - o pacote do longo usa os capítulos medidos na junção e a capa deitada (16:9), tirada da cena de um take ("T2:S05");
       - falta a 101 (o primeiro longo, com o Wedson).
     - 14/11, **o Material dinâmico, o estilo do perfil da Edilaine** (tarefas 102 a 107): "hoje ela vai usar o editor Tavares para criar os próximos vídeos"; "mandar o conteúdo, o áudio, o vídeo, emojis e sons, tudo dentro da pasta Edilaine Tavares"; "não mexa em nada que já foi feito":
       - o conhecimento veio da sessão do Zelda, feita no aplicativo do Claude. A conversa não ficou salva neste PC, mas a pasta `Desktop\Edilaine Tavares` tem o diário das 16 sessões, as regras, o glossário e o registro das versões v1 a v3 do vídeo do Hookshot (3:25, 1080p60, -14 LUFS);
       - o estilo `dinamico` faz o vídeo só com o material (o caminho 6M a 9M de sempre), Short ou vídeo longo. A decupagem recebe as regras de qualidade (`motores/edicao/DINAMICO.md`) e a mídia comum do perfil (`04_midia_comum`, pelo caminho `comum/…`);
       - o motor de edição ganhou campos opcionais: 60 quadros, vídeo longo em 1440p ou 4K, efeitos sonoros, cartões, emojis, transição em flash ou fade preto, o som do jogo por baixo da voz e o foco do corte vertical. A rede de segurança prova que o roteiro de hoje monta igual ao motor de antes, quadro a quadro e no som;
       - o painel põe a qualidade pelo bruto: o Short em 1080x1920, o longo em 4K ou 1440p, e 60 quadros quando a gravação tem 60. A conferência confere a resolução do roteiro;
       - na pasta dela, a marca do canal e os sons foram para `04_midia_comum/`, com o like da Navi refeito com fundo transparente. O material do vídeo do Hookshot foi para a pasta dele;
       - tarefa 109, os olhos da decupagem ("pode fazer, mas sem mexer no que não precisa"). A 6M do dinâmico faz as folhas da gameplay: uma miniatura a cada 2 s, pelos quadros-chave, e a gravação de 9 min em 4K AV1 vira 10 folhas em 6 s. A decupagem escolhe a imagem de cada frase olhando as folhas e depois revisa a folha da edição. Os outros estilos não mudam;
       - faltam:
         - a 106: o primeiro Short, com o nome do canal e a conta da Dini no perfil;
         - a 107: o vídeo longo em 4 blocos de 3 minutos, com aprovação;
         - a 108: a busca do dia vira a ficha de gravação, com a sabatina (o grill-me adaptado) antes.
     - 15/11, **o modo história do Atlas 2.0** (tarefa 115): "evoluir o nosso pra ficar praticamente idêntico a forma de editar, roteiro, a ordem das cenas, gancho, e o final deixe o nosso como está"; "muito cuidado pra n mexer onde n precisa":
       - a análise: 7 Shorts do Isso Virou História, quadro a quadro, com o som medido e as falas transcritas pelo VoiceStudio. Os vídeos estão em `Curiosidades do mundo em mapas\melhorias`;
       - o modo é uma chave do canal (no Inspetor, "Modo história"), só no Atlas 2.0. O Roma em Mapas e o Atlas 2.0 sem o modo saem iguais (a rede de segurança dos quadros de controle passou);
       - no motor:
         - o mar azul-marinho, a terra mais escura, o satélite sem as fronteiras e o pé da tela escuro;
         - o país pintado com a hachura fina e a borda creme;
         - as letras deles, de licença OFL: a Alegreya Sans e a EB Garamond;
         - a legenda a 65% da tela, que espera o título acabar;
         - o título em duas linhas, com a palavra-chave em dourado;
         - a linha do tempo (o elemento `ano`);
         - o retrato em moldura dourada e o alfinete redondo;
         - o desenho de época sem o adesivo branco, a fila de soldados que marcha, o `documento` e o `anel` com foco;
       - o roteiro segue o molde deles: a pergunta, a tensão, as datas em ordem, os "Mas", a pergunta com resposta curta e a pergunta de volta perto do fim. O nosso fecho e a ponte do laço continuam. O painel põe as pausas entre as cenas: depois da pergunta, da resposta curta e da data com vírgula, e antes do "Mas". O Short vai até 100 s, com 235 palavras no modo (o resto do tempo são as pausas);
       - a música não mudou: medida, a deles fica uns 8 dB abaixo da voz nas pausas, como a nossa;
       - no pacote do modo vai o SEO deles: o título com #Shorts no fim, a descrição curta com 4 ou 5 hashtags e sem tags. Os créditos das fotos e do mapa continuam;
       - o desenho que o ComfyUI gera sai como ilustração de época, no lugar do boneco 3D;
       - os sons do modo (115i): o Demucs separou a voz dos Shorts deles, e eles têm de 2 a 16 efeitos no vídeo inteiro (o nosso Atlas 2.0, uns 35 por minuto). No modo, sai o clique de cada coisa e o ding; entram os sons de época da Kenney (moedas, marcha, papel e espada), que o elemento pede com `"som"`;
       - a câmera deles (medida nos 7 Shorts): parada uns 49% do tempo, aproximando devagar uns 36% (2% de zoom por segundo) e quase sem corte seco (um por vídeo);
       - o ComfyUI (115j): liga sem a memória travada, depois do erro 1450 do Windows no vídeo 04; o quadro-chave que falhou só no desenho reaproveita o projeto do Claude ao rodar de novo; o estilo de época pede só o assunto, e o desenho guardado com outro estilo é refeito;
       - o Wedson ligou o modo e os 100 s no Lupa no Mapa em 15/11 e refez o roteiro e o quadro-chave do vídeo 04 no molde.
     - 15/11, **o Atlas único** (tarefa 116), depois da análise quadro a quadro do Chile (vídeo 06 do Lupa): "esse vídeo ficou bem confuso [...] Os quadriculados não gostei [...] umas pausas"; "faça um padrão global de Atlas aí, com a perfeição"; "os atlas, junte todos em um só":
       - a tela tem três visuais: Pergaminho, Satélite e Atlas. O Atlas é o Atlas 2.0 com o modo história, sempre (sem a caixa do modo), no Lupa e no Roma. O padrão fica no Inspetor do canal; o Refazer escolhe o visual e a duração só de um vídeo; a caixa "Próximo vídeo" saiu, e o Short ou o Longo se escolhe ao criar o vídeo. O vídeo longo deitado continua como estava;
       - as pausas: o buraco entre as falas é contado da última palavra de uma cena à primeira da seguinte (0,2 s, como neles), e a pausa do modo é o tempo total. O Chile cairia de 90,5 s para uns 83 s;
       - a pintura sem quadriculado: o território desenhado à mão sai igual ao país pintado (a listrinha fina);
       - a legenda a 69% da tela; o ano com a ampulheta (vira quando o ano muda, a areia escorre, sem um ano por cima do outro e nítido no movimento da câmera);
       - uma informação por vez: um painel por vez e o título sozinho (o pedido e a conferência do desenho);
       - os desenhos de época voltam a balançar de leve.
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
