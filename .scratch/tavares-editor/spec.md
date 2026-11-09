# Especificação: painel Tavares Editor (versão 1)

Status: ready-for-agent

Origem: três rodadas de perguntas respondidas pelo Wedson em 07/11/2026 (`docs/perguntas-rodada-1.md` a `-3.md`), com o resumo confirmado em `docs/decisoes.md`. As decisões técnicas de repositório, rastreador e testes vêm das perguntas Q28 a Q30, no mesmo dia.

## Problema

Hoje, cada vídeo da Fábrica de Vídeos Dark depende de uma conversa longa com o Claude, de scripts soltos, de arquivos `.bat` e de comandos do PowerShell colados à mão. As pastas misturam canais e vídeos. Não dá para ver em que etapa cada vídeo está, nem retomar um nicho parado sem reler a conversa inteira. A esposa do Wedson também quer produzir, e não tem como usar esse processo. Além disso, nada pode rodar sozinho nem ligar com o Windows. Um agente que fazia isso já foi barrado.

## Solução

Um painel que roda no próprio PC (pcprincipal) e é aberto pelo atalho da Área de Trabalho, numa janela própria. Quem está usando escolhe o próprio perfil, cria ou continua um nicho, escolhe o canal modelo, o formato e o estilo, e acompanha cada canal e cada vídeo por etapas: da mineração às métricas. O painel cria e numera as pastas, dispara cada etapa (o Claude Code para pensar, o VoiceStudio para a voz, os motores Python para montar), mostra o andamento ao vivo, para quando precisa de uma decisão e espera aprovação em cinco pontos. A placa de vídeo é uma só, então a produção passa por uma fila única, que dá para pausar e retomar. Enquanto a janela estiver aberta, o painel trabalha. Quando a janela fecha, a fila pausa e tudo desliga. Um instalador confere os programas e instala o que faltar, pedindo permissão para cada um. O botão "Atualizar" traz versões novas do GitHub.

## Histórias de usuário

### Abrir, fechar e janela

1. Como usuário, quero abrir o painel por um atalho na Área de Trabalho, para não precisar abrir terminal nem digitar comando.
2. Como usuário, quero que o painel abra numa janela própria, sem barra de endereço, para que pareça um programa e não um site.
3. Como usuário, quero que o painel só funcione com a janela aberta, para ter certeza de que nada roda escondido.
4. Como usuário, quero minimizar a janela sem que a fila pare, para usar o PC enquanto os vídeos são produzidos.
5. Como usuário, quero que o PC não entre em suspensão enquanto a fila estiver produzindo, para não perder uma montagem no meio.
6. Como usuário, quero que o PC volte a poder suspender quando a fila terminar ou for pausada, para não gastar energia à toa.
7. Como usuário, quero que o botão "Fechar painel" pergunte "Tem N vídeos na fila. Pausar e fechar?" quando houver trabalho na fila, para não interromper sem querer.
8. Como usuário, quero que fechar a janela pelo X também pause a fila e desligue o servidor, para que fechar sempre signifique parar.
9. Como usuário, quero que, ao abrir de novo, a fila espere eu clicar em Retomar, para decidir a hora de voltar a usar a placa.
10. Como usuário, quero que recarregar a página não desligue o painel, para não perder nada por apertar F5.
11. Como usuário, quero ver numa janela de console minimizada que o servidor está ligado, para saber o que está rodando no PC.

### Perfis

12. Como usuário, quero que o painel pergunte "Quem está usando?" ao abrir, para eu e minha esposa termos espaços separados.
13. Como usuário, quero criar um perfil com nome e pasta do estúdio, para começar a produzir.
14. Como usuário, quero escolher a pasta do estúdio pela janela de pastas do Windows, com uma sugestão já preenchida, para não digitar caminho.
15. Como usuário, quero que um perfil não veja os nichos, canais e vídeos do outro, para cada um cuidar do próprio trabalho.
16. Como usuário, quero entrar sem senha, porque é o PC de casa.
17. Como usuário, quero trocar de perfil sem fechar o painel, para dividir o PC com minha esposa.
18. Como usuário, quero guardar no meu perfil a minha chave da YouTube Data API, para minerar e ler métricas.
19. Como usuário, quero que a chave apareça mascarada na tela depois de salva, para ninguém copiar olhando a tela.
20. Como usuário, quero que o painel me guie na criação da chave da YouTube Data API, com o link direto de cada passo e o que deve aparecer na tela, para não me perder no Google Cloud.
21. Como usuário, quero cadastrar as três assinaturas do Claude (Wedson, Wedson 81 e Dini), cada uma com o seu login, para não ficar preso a uma só.
22. Como usuário, quero que, quando a conta da vez bater no limite, o painel continue a mesma etapa na próxima conta, sem perder o contexto, para a produção não parar.
23. Como usuário, quero ver em cada conta se ela está livre ou até que horas está no limite, para saber quanto ainda dá para produzir.
24. Como usuário, quero definir a voz padrão do meu perfil, para não escolher do zero em cada canal.

### Estúdio e pastas

25. Como usuário, quero ver meu estúdio como uma árvore de nichos, canais e vídeos, para enxergar tudo de uma vez.
26. Como usuário, quero que cada nicho seja uma pasta com o nome dele, para achar no Explorer.
27. Como usuário, quero que os canais sejam pastas numeradas dentro do nicho ("01 - Roma em Mapas"), para manter a ordem em que foram criados.
28. Como usuário, quero que os vídeos sejam pastas numeradas dentro do canal ("01 - Piratas"), pelo mesmo motivo.
29. Como usuário, quero que o painel corrija sozinho nomes com caracteres que o Windows não aceita, para não dar erro ao criar a pasta.
30. Como usuário, quero escolher outra pasta ao criar um nicho (outro disco, por exemplo), com a pasta do perfil já preenchida, para espalhar os arquivos quando o disco encher.
31. Como usuário, quero um botão "Abrir pasta" em cada nicho, canal e vídeo, para ir direto aos arquivos.
32. Como usuário, quero que o painel nunca apague nada, para não perder trabalho.
33. Como usuário, quero que refazer uma etapa guarde a versão anterior, para voltar atrás se a nova ficar pior.

### Nicho e canal

34. Como usuário, quero criar um nicho com nome e descrição, para organizar a pesquisa.
35. Como usuário, quero continuar um nicho em andamento, vendo onde cada canal parou, para retomar sem reler nada.
36. Como usuário, quero criar um canal informando direto o canal gringo modelo, para pular a mineração quando eu já souber qual quero.
37. Como usuário, quero escolher o formato do canal (Vertical para Shorts, Reels e TikTok, ou Longo), para o painel saber as medidas e a duração.
38. Como usuário, quero escolher o estilo do canal numa lista com exemplo, situação e o que falta para cada um, para decidir sabendo o que funciona hoje.
39. Como usuário, quero que os estilos indisponíveis apareçam com o motivo ("precisa do Higgsfield conectado"), para saber o que fazer para ligá-los.
40. Como usuário, quero escolher a voz do canal entre as vozes do VoiceStudio, com o botão Ouvir para cada uma, para o canal ter sempre a mesma voz.
41. Como usuário, quero um aviso claro quando o VoiceStudio estiver fechado ("Abra o VoiceStudio e espere Motor pronto"), para saber por que a lista de vozes não apareceu.

### Etapas do canal (1 a 5)

42. Como usuário, quero rodar a mineração (etapa 1) dentro do nicho, com termos, idiomas e regiões, para achar canais gringos novos que estão bombando.
43. Como usuário, quero que a mineração use a busca da API oficial e a busca interna do YouTube pelo yt-dlp, com os números conferidos pela API, para achar mais canais sem dados errados.
44. Como usuário, quero que a mineração siga sem a API, só pelo terminal, quando não houver chave ou a cota do dia acabar, para não ficar travado.
45. Como usuário, quero ver quanto da cota diária da API já foi gasto, para saber quantas buscas ainda cabem.
46. Como usuário, quero que o filtro (etapa 2) aplique as regras da Fábrica (canal com até 3 semanas, 3 ou mais vídeos com 100 mil views, tema universal adaptável ao Brasil, sem compilação de terceiros nem personagem com dono), para receber só candidatos bons.
47. Como usuário, quero aprovar o canal escolhido (aprovação 1) numa lista de candidatos com números e motivo, e dar nome ao canal brasileiro, para o painel criar a pasta numerada do canal.
48. Como usuário, quero que a pesquisa do nicho fique guardada na pasta do nicho, para criar outro canal depois a partir dela.
49. Como usuário, quero que o micropúblico (etapa 3) e o dissecar formato (etapa 4) rodem sozinhos depois da aprovação, para não precisar clicar em cada etapa.
50. Como usuário, quero que o dissecar formato use as legendas dos vídeos do canal modelo baixadas pelo yt-dlp, para o Claude estudar o roteiro de verdade.
51. Como usuário, quero receber 15 pautas (etapa 5) e aprovar quais viram vídeo (aprovação 2), para controlar o que entra na produção.
52. Como usuário, quero criar um vídeo a partir de uma pauta aprovada com um clique, para começar a produção dele.

### Etapas do vídeo (6 a 12)

53. Como usuário, quero que o roteiro (etapa 6) saia no molde do canal e passe pelo humanizer, para não soar como IA.
54. Como usuário, quero aprovar ou reprovar o roteiro (aprovação 3), com um comentário do que mudar, para o Claude refazer na direção certa.
55. Como usuário, quero ver o quadro-chave do estilo (etapa 7) antes de narrar e montar, para não gastar uma hora de render num visual errado.
56. Como usuário, quero aprovar ou reprovar o quadro-chave (aprovação 4), com comentário, para acertar o visual primeiro.
57. Como usuário, quero confirmar a voz com um clique antes de cada narração (etapa 8), com a voz do canal já marcada, para trocar quando precisar.
58. Como usuário, quero ouvir cada parte da narração e refazer só uma parte, para corrigir uma palavra sem refazer tudo.
59. Como usuário, quero que a montagem (etapa 9) saia em 1080p com NVENC em qualidade alta, para o vídeo ter qualidade.
60. Como usuário, quero uma prévia rápida antes da montagem final, para conferir o ritmo sem esperar o render inteiro.
61. Como usuário, quero pedir ajustes (etapa 10) escrevendo o que mudar, para o Claude mexer no projeto e montar de novo.
62. Como usuário, quero assistir ao vídeo final dentro do painel e aprovar ou reprovar (aprovação 5), para fechar o vídeo.
63. Como usuário, quero receber o pacote de publicação (etapa 11): vídeo, capa, título, descrição, tags e o lembrete de marcar "conteúdo alterado ou sintético", tudo pelo humanizer, para publicar rápido.
64. Como usuário, quero um botão de copiar para cada campo do pacote, para colar no YouTube Studio.
65. Como usuário, quero um botão que abra o YouTube Studio na página de envio, para subir o vídeo eu mesmo.
66. Como usuário, quero colar o link do vídeo publicado e ver views, curtidas e comentários (etapa 12), para medir sem abrir o Studio.
67. Como usuário, quero preencher retenção e taxa de cliques em dois campos, para guardar os números que só o Studio mostra.
68. Como usuário, quero ver no canal o placar dos vídeos testados e a regra da Fábrica (testar de 10 a 15 antes de escalar ou descartar), para decidir o futuro do canal.

### Perguntas, terminal e Claude

69. Como usuário, quero que o Claude pare a etapa e me pergunte quando precisar de uma decisão, para não decidir algo importante por mim.
70. Como usuário, quero ver a pergunta como formulário, no formato das rodadas (pergunta, opções e recomendação), para responder em um clique quando concordo.
71. Como usuário, quero que a etapa continue de onde parou depois que eu respondo, para não perder o que já foi feito.
72. Como usuário, quero que a criação do canal e as pautas sejam conduzidas pelo grilling, em rodadas, para tudo ser decidido antes de produzir.
73. Como usuário, quero um botão "Abrir no terminal" em cada canal e vídeo, que abre o Claude Code naquela pasta e com o login do meu perfil, para conversar livremente quando quiser.
74. Como usuário, quero um botão "Copiar pedido" em cada etapa do Claude, para colar o pedido numa conversa caso o modo automático falhe.
75. Como usuário, quero ver ao vivo o que o Claude está fazendo em cada etapa, para saber que não travou.

### Fila

76. Como usuário, quero que tudo que é produzido passe por uma fila única, um trabalho por vez, porque a placa de vídeo é uma só.
77. Como usuário, quero ver a fila com o perfil, o vídeo e a etapa de cada item, para saber de quem é o que está rodando.
78. Como usuário, quero pausar e retomar a fila, para liberar a placa quando eu precisar dela.
79. Como usuário, quero tirar da fila um item que ainda não começou, para mudar de ideia.
80. Como usuário, quero que um item interrompido pelo fechamento do painel recomece de onde dá ao retomar, aproveitando o que os motores já fizeram, para não perder horas de render.
81. Como usuário, quero ver o log de cada item da fila, para entender um erro.
82. Como usuário, quero que um erro numa etapa apareça em português, com o que fazer, e que a fila siga para o próximo item, para um problema não travar tudo.

### Estilos

83. Como usuário, quero produzir no estilo mapa ilustrado (motor do Short 01) no formato Vertical, para continuar o Roma em Mapas.
84. Como usuário, quero produzir no estilo documentário com imagens do Wikimedia no formato Longo, com a trava de um tipo de imagem só (pintura, gravura ou foto), para não repetir o erro do Vídeo 01.
85. Como usuário, quero que os estilos do Edit Labs (colagem histórica, explicador Vox, documentário de arquivo, colagem com camadas) fiquem na lista e funcionem quando o Higgsfield estiver conectado, para usá-los quando eu tiver conta.
86. Como usuário, quero que o painel peça permissão antes de instalar o plugin do Edit Labs, para não instalar o que não vou usar.

### Contexto, regras do canal e frescor

102. Como usuário, quero que cada pasta (nicho, canal, vídeo) guarde o contexto do que foi decidido e do próximo passo, para nada se perder ao trocar de conta, de sessão ou de PC.
103. Como usuário, quero que o que o painel aprende do canal modelo (roteiro, ganchos, ritmo, DNA visual) vire uma skill do canal, para todo vídeo seguir as mesmas regras.
104. Como usuário, quero que o painel proponha atualizar a skill do canal quando um vídeo valida, para as regras melhorarem com o que funcionou.
105. Como usuário, quero que a mineração tenha prazo de validade e avise quando estiver velha, porque o que viraliza muda rápido.
106. Como usuário, quero uma checagem do que está bombando no nicho agora antes de cada lote de pautas, para as pautas seguirem o momento.

### Vídeo a partir do meu material

107. Como usuário, quero escolher em "Novo vídeo" entre criar a partir de uma pauta ou a partir do meu material, sem um jeito afetar o outro.
108. Como usuário, quero arrastar gravações, áudios, fotos e músicas para campos separados na tela, e encontrar tudo organizado em subpastas do material do vídeo.
109. Como usuário, quero que o painel transcreva as minhas falas com o tempo de cada palavra, para o Claude decidir os cortes pela fala.
110. Como usuário, quero aprovar a decupagem (o que fica, o que sai e a ordem) antes da montagem, para o vídeo dizer o que eu quero.
111. Como usuário, quero que a montagem corte erros e silêncios, ponha legenda palavra por palavra, enquadre o meu rosto no Vertical e use o meu material de apoio e o banco de assets, para não precisar abrir o editor.
112. Como usuário, quero receber também a timeline do Premiere, para retocar quando quiser.
113. Como usuário, quero tirar cortes verticais do mesmo material do vídeo longo, e 3 versões com ganchos diferentes, para validar mais rápido.

### Banco de assets

114. Como usuário, quero que imagens, ícones, trechos e músicas usados num vídeo vão para um banco do meu perfil, classificado e com a origem e a licença, para reaproveitar depois em qualquer canal.

### Instalação e atualização

87. Como usuário, quero um instalador que confira Python 3.12, FFmpeg, Node, Git com Git Bash, yt-dlp, Deno e Claude Code, para saber o que falta.
88. Como usuário, quero que o instalador peça permissão para cada programa antes de instalar, para decidir o que entra no meu PC.
89. Como usuário, quero que o instalador instale as skills fabrica-videos-dark, humanizer e mattpocock, para o Claude trabalhar do jeito combinado.
90. Como usuário, quero que o instalador só avise quando faltar o VoiceStudio, porque ele tem instalação própria.
91. Como usuário, quero que o instalador crie o atalho na Área de Trabalho e nada no início do Windows, para o painel só abrir quando eu quiser.
92. Como usuário, quero uma tela "Programas" no painel com o que está instalado, a versão e o que falta, para conferir depois da instalação.
93. Como usuário, quero um botão "Atualizar" que mostre o que mudou antes de baixar a versão nova do GitHub, para saber o que estou instalando.
94. Como usuário, quero que a atualização não toque nas minhas pastas do estúdio nem nos dados do perfil, para não perder nada.

### Migração

95. Como Wedson, quero que o Roma em Mapas (motor, Short 01 e pautas 02 a 06) seja copiado para o meu perfil, no nicho "História e impérios em mapas", canal "01 - Roma em Mapas", para continuar dali.
96. Como Wedson, quero que a pasta "Videos Dark Tavares" fique intacta depois da cópia, para conferir antes de mexer nela.
97. Como Wedson, quero um relatório da cópia (arquivos copiados e conferidos), para confiar que nada faltou.

### Segurança

98. Como usuário, quero que o painel só aceite conexões do próprio PC, para ninguém da rede mexer nas minhas pastas.
99. Como usuário, quero que um site aberto no navegador não consiga mandar comandos para o painel, para não ser atacado por uma página maliciosa.
100. Como usuário, quero que chaves e logins nunca apareçam em log, em tela ou no Git, para não vazarem.
101. Como usuário, quero que o Claude, nas etapas automáticas, só mexa na pasta da etapa e só use as ferramentas liberadas para ela, para não sair fazendo coisa no PC.

## Decisões de implementação

### Arquitetura

- Servidor local em Python (FastAPI), tela em React com TypeScript (Vite). Os dados de estado ficam num SQLite, e o conteúdo fica nas pastas do estúdio. O servidor entrega a tela já compilada, então só existe um processo.
- O servidor escuta só em 127.0.0.1. O lançador gera um token de sessão a cada abertura e o entrega à janela pela URL. Toda chamada à API exige esse token, e o servidor recusa `Host` ou `Origin` que não sejam o próprio endereço local. Isso impede que um site aberto no navegador use o painel.
- Lançador: abre o servidor numa janela de console minimizada, com título "Tavares Editor (servidor)", e o Chrome em modo aplicativo (o Edge fica de reserva) apontando para o endereço local. Não cria nada no início do Windows.
- Ciclo de vida: a tela manda sinal de vida a cada poucos segundos. Sem sinal por cerca de 20 segundos, o servidor pausa a fila, encerra o trabalho em andamento de forma limpa e desliga. Esse intervalo cobre um F5. O botão "Fechar painel" mostra a confirmação com o número de itens na fila. O X da janela só pode mostrar o aviso padrão do navegador ("Sair do site?"), porque os navegadores não deixam personalizar esse texto; por isso existe o botão próprio.
- Anti-suspensão: enquanto há item rodando, o servidor pede ao Windows para não suspender (estado de execução contínua) e libera quando a fila esvazia ou pausa.
- Dados do painel (banco, logins do Claude por perfil, chaves) ficam na pasta de dados do usuário do Windows, fora do repositório e fora do estúdio. A atualização nunca toca nessa pasta nem no estúdio.

### Interface: visual de editor de vídeo

Pedido do Wedson em 07/11/2026: tema parecido com o do CapCut ou do Premiere, só na interface (cores, painéis, densidade). Não entram logotipos, nomes nem ícones dessas marcas.

- **Layout de editor**, com cinco áreas encostadas:
  - barra superior fina: perfil ativo, situação do VoiceStudio e da placa, resumo da fila, Atualizar e Fechar painel;
  - coluna esquerda "Estúdio": árvore de nichos, canais e vídeos, como o painel de projeto de um editor;
  - centro "Monitor": o que a etapa produziu (quadro-chave, player do vídeo, áudio da narração, roteiro, candidatos);
  - coluna direita "Inspetor": etapas do item selecionado, aprovações, perguntas e botões de ação;
  - faixa inferior "Fila": os itens como blocos numa linha do tempo, coloridos pelo tipo de trabalho, com o item que está rodando destacado e a barra de progresso.
- **Cores** (tokens CSS, tema escuro único):

| Token | Cor | Uso |
| --- | --- | --- |
| fundo | #111113 | fundo da janela |
| painel | #1a1a1e | áreas do layout |
| painel elevado | #222228 | cartões, campos, menus |
| borda | #2c2c33 | divisórias de 1 px |
| texto | #e8e8ec | texto principal |
| texto secundário | #9d9da8 | legendas, rótulos |
| acento | #1fc8d8 | ação principal, seleção, item rodando |
| azul | #3b8cf0 | links e foco do teclado |
| sucesso | #3ccf7a | concluída, aprovada |
| aviso | #f2b441 | esperando você |
| erro | #f0566a | falhou |
| fila: Claude | #8b6cf0 | blocos de etapas do Claude |
| fila: voz | #1fc8d8 | blocos de narração |
| fila: render | #3b8cf0 | blocos de montagem |

- Texto em contraste AA sobre os painéis. Botão principal com fundo no acento e texto escuro.
- Tipografia: Inter, embutida no painel para funcionar sem internet, com 13 px no corpo e números tabulares nos contadores. Cantos de 6 px e ícones Lucide.
- Tela em português do Brasil, pensada a partir de 1280 px de largura. Em janela menor, Inspetor e Fila viram abas.

### Módulos (cada um com interface pequena e implementação funda)

1. **Perfis**: criar, listar, escolher e editar perfil. Cada perfil tem nome, pasta do estúdio, voz padrão, chave da YouTube Data API (guardada na pasta de dados e devolvida pela API só mascarada) e a ordem preferida das contas do Claude. Toda consulta é filtrada pelo perfil ativo.
2. **Estúdio**: único módulo que cria pastas. Faz nicho (só nome), canal (`NN - nome`) e vídeo (`NN - título`). O número é o maior existente mais um. Limpa nomes para o Windows (caracteres proibidos, nomes reservados, espaço e ponto no fim, limite de caminho). Grava em cada pasta um manifesto JSON com o id, para o painel reencontrar a pasta. Recusa qualquer caminho fora da pasta do perfil ou do nicho. Não apaga: refazer uma etapa move a saída anterior para uma subpasta de versões com data e hora.
3. **Etapas**: máquina de estados das 12 etapas.
   - As etapas 1 (Minerar) e 2 (Filtrar) rodam no **nicho**, porque o canal ainda não existe. Aprovar o canal escolhido (aprovação 1) cria a pasta numerada do canal com o canal modelo, o nome brasileiro, o formato, o estilo e a voz. Um canal criado direto com o canal modelo informado começa na etapa 3.
   - As etapas 3 (Micropúblico), 4 (Dissecar formato) e 5 (Pautas) rodam no canal. As etapas 6 a 12 rodam no vídeo.
   - Estados de cada etapa: bloqueada, pronta, na fila, rodando, esperando resposta, esperando aprovação, concluída, falhou, desatualizada.
   - Aprovações: canal escolhido (1), pautas (5), roteiro (6), quadro-chave (7) e vídeo final (10). Mais a confirmação da voz antes da etapa 8. Reprovar exige comentário, e a etapa volta a "pronta" com o comentário como entrada.
   - Etapas sem aprovação seguem sozinhas para a próxima: entram na fila quando a anterior conclui.
   - Refazer uma etapa marca as seguintes como "desatualizada", sem apagar nada.
   - Cada etapa declara os arquivos que precisa produzir. A etapa só conclui se eles existirem e passarem na validação: por exemplo, o projeto de cada motor é conferido contra o esquema do motor.
4. **Fila**: um trabalho por vez para todos os perfis, em ordem de chegada. Persistida no banco. Pausar, retomar e tirar item que não começou. Ao abrir o painel, a fila começa pausada. Um item interrompido volta como "na fila" e roda de novo do começo da etapa. Os motores já pulam o que estiver feito (quadros, narrações e imagens prontas), então o render continua de onde parou. Um erro marca a etapa como "falhou", com a mensagem em português, e a fila segue. Cada item tem um log próprio guardado na pasta da etapa.
5. **Eventos ao vivo**: canal de eventos do servidor para a tela (Server-Sent Events) com mudança de estado, progresso, linhas de log e perguntas novas.
6. **Executor Claude**: roda `claude -p` com o diretório de trabalho na pasta da etapa, o `CLAUDE_CONFIG_DIR` da conta da vez (módulo 17), saída em fluxo JSON (para o progresso ao vivo) e a lista de ferramentas liberadas daquela etapa (leitura e escrita na pasta, busca na web onde fizer sentido, e só os comandos necessários, como o yt-dlp e os motores). Nunca usa o modo que pula permissões. Guarda o id da sessão para retomar com `--resume` depois de uma pergunta. Os pedidos de cada etapa são modelos versionados no repositório e citam as skills (fabrica-videos-dark, humanizer, grilling) e os arquivos que a etapa precisa entregar.
7. **Perguntas**: protocolo entre o Claude e a tela. Quando precisa de uma decisão, o Claude grava um arquivo de perguntas na pasta da etapa e encerra. O painel valida o arquivo, mostra o formulário e grava as respostas ao lado. Depois retoma a sessão do Claude, avisando que as respostas estão lá. Formato de cada pergunta: id, título, texto, opções (opcional), recomendação e se aceita várias opções. O "sim" aceita todas as recomendações de uma vez.
8. **VoiceStudio**: status (motor pronto ou não), lista de vozes pela API (`GET /profiles`), amostra de cada voz (`/profiles/<id>/audio`), geração de fala e transcrição palavra por palavra. A narração em si é feita pelos motores, que leem a voz do projeto. O painel grava no projeto a voz confirmada.
9. **Motores**: o motor do mapa e o do documentário entram no repositório como parte do painel (deixam de ser copiados para cada pasta). O painel chama cada um como subprocesso, com a lista de argumentos (nunca pela linha de comando do shell), e lê o progresso das linhas de log. Prefatoração necessária: progresso em formato legível pela máquina, opção de gerar só alguns quadros (para o quadro-chave) e um modo de teste que rode sem VoiceStudio e sem placa (o do mapa já tem `--teste`).
10. **YouTube**: busca, canais e vídeos pela YouTube Data API v3. Uma busca gasta 100 unidades, e ler canais e vídeos gasta 1 unidade. A cota diária é de 10.000 unidades, com o contador mostrado na tela. A busca interna (filtro "Shorts deste mês") e as legendas do canal modelo vêm pelo yt-dlp. Sem chave ou sem cota, só o yt-dlp, com pausa entre chamadas para não disparar o "confirme que não é um robô".
11. **Estilos**: catálogo com id, nome, formato, motor, situação (disponível ou indisponível, com o motivo) e a checagem do que falta.
    - Estilo 1, mapa ilustrado: o Claude gera o projeto de cenas a partir do roteiro, e o quadro-chave é a renderização de três quadros do projeto.
    - Estilo 2, documentário: o Claude escolhe as imagens e marca o tipo de cada uma, e a trava recusa um projeto com mais de um tipo. O quadro-chave é a capa mais uma grade com todas as imagens escolhidas.
    - Estilos 4 a 7, Edit Labs: a etapa de montagem é entregue ao Claude com a skill do estilo, na pasta do vídeo. O plugin é instalado com permissão na primeira vez. O código do Edit Labs não é copiado, porque o repositório dele não tem licença.
12. **Sistema Windows**: janela de escolher pasta, abrir pasta no Explorer, abrir o terminal na pasta com o Claude e o login do perfil, abrir link no navegador, anti-suspensão e Chrome em modo aplicativo. É o único módulo que conhece o Windows. No Linux, ele tem uma versão para desenvolvimento.
13. **Programas e instalador**: detecta cada programa e a versão. Instala pelo winget com permissão item por item. O Claude Code vem pelo instalador oficial da Anthropic quando não houver pacote no winget. O instalador também instala as skills na pasta de skills do usuário, cria o ambiente Python do painel, compila a tela e cria o atalho. O VoiceStudio só gera aviso.
14. **Atualizar**: o painel é clonado do GitHub por HTTPS. No primeiro uso, o Git Credential Manager (que vem com o Git para Windows) pede o login do GitHub no navegador. O botão "Atualizar" busca as novidades, mostra as mensagens dos commits novos e só então aplica, sem mesclar nada à força. Reinstala dependências se elas mudaram e recompila a tela.
15. **Migração**: copia do "Videos Dark Tavares" para o perfil do Wedson o Short 01 (projeto, roteiro, descrição revisada, música e o MP4 já renderizado) e as pautas 02 a 06 em `PAUTAS.md`, que viram pautas aprovadas do canal. Confere cada arquivo copiado por hash e grava um relatório. Nunca escreve na pasta de origem. Nada da Bíblia vai junto.
16. **Pacote e métricas**: o pacote é gerado pelo Claude com o humanizer e gravado na pasta do vídeo, com botões de copiar e o link de envio do YouTube Studio. As métricas públicas vêm da API pelo link do vídeo. Retenção e taxa de cliques são digitadas. O placar do canal mostra os vídeos testados contra a regra dos 10 a 15.
17. **Contas do Claude em rodízio** (rodada 4, substitui a ideia de um login fixo por perfil): cadastro das contas, cada uma com uma pasta de configuração própria na pasta de dados. Todas apontam a pasta de conversas para um mesmo lugar (junção de pastas no Windows), para uma conta retomar a sessão de outra. O executor lê o fluxo JSON do `claude -p` e reconhece o erro de limite e o horário de renovação ("resets 3pm", "resets Nov 9, 7am"). Ele marca a conta como bloqueada até esse horário (sem horário, 5 horas) e repete a etapa na próxima conta livre da ordem do perfil, retomando a mesma sessão. Com todas bloqueadas, a etapa fica "esperando conta" com o horário da primeira que libera, e a fila passa para itens que não usam o Claude. O "Abrir no terminal" usa a conta livre da vez. O `contas.py` do Wedson no Linux serve de referência.
18. **Contexto por pasta** (Q35): cada nicho, canal e vídeo tem um `CONTEXTO.md` no formato do `handoff` (decisões, aprovações com comentários, estado e próximo passo). O pedido de toda etapa manda o Claude ler o contexto do canal e do vídeo antes de começar e atualizar o do alvo no fim. O painel também acrescenta ali as aprovações e as reprovações. A etapa não conclui se o contexto não foi atualizado.
19. **Skill do canal** (Q36): a etapa 4 grava as regras do canal (estrutura de roteiro, ganchos, ritmo e DNA visual: fundo, assets, legenda, corte, cores e movimento) como uma skill na pasta do canal, com versão e data de cada regra. Todo pedido de etapa do canal a carrega. Quando um vídeo valida na etapa 12, o painel propõe uma atualização da skill, que só entra com aprovação.
20. **Frescor** (ressalva da Q36: o que viraliza muda rápido): resultado de mineração vale 7 dias e depois aparece como "desatualizado", com o botão de minerar de novo. Antes de cada lote de pautas, a etapa 5 confere o canal modelo e os vídeos do nicho que mais cresceram nos últimos 7 dias, sempre com os números do dia pela API. Regra da skill do canal com mais de 30 dias sem vídeo validado vai para revisão.
21. **Vídeo a partir do meu material** (Q37 a Q39): "Novo vídeo" pergunta o jeito: pauta (etapas 6 a 9 de sempre) ou material próprio. No material próprio, as etapas são: 6M Material, 7M Decupagem (aprovação), 8M Quadro-chave (aprovação) e 9M Montagem. Depois, as etapas 10 a 12 são as mesmas. A pasta do vídeo ganha `material/`, com as subpastas `gravacoes`, `audios`, `fotos`, `musicas` e `outros`. A tela tem um campo de arrastar para cada tipo, que envia o arquivo para a subpasta certa sem apagar nada que já esteja lá. A etapa 6M lista e mede os arquivos e transcreve as falas com o tempo de cada palavra (VoiceStudio). A 7M é o Claude propondo o roteiro de edição (trechos com início e fim, o que sai e por quê, a ordem e as cenas de apoio), seguindo a skill do canal. Esse jeito existe só quando o usuário escolhe não seguir a criação automática.
22. **Motor de edição** (motor 3, Q40: próprio e grátis): recebe o material e o roteiro de edição aprovado. Faz cortes, legenda palavra por palavra no estilo do canal, enquadramento vertical pelo rosto (detecção de rosto do OpenCV), zoom de ênfase, o layout "você embaixo e a animação em cima", cenas de apoio (B-roll) e música. Sai em 1080p com NVENC em qualidade alta, com a timeline do Premiere. Segue as convenções dos outros motores: pasta como argumento, progresso em JSON, modo de teste, quadro-chave e retomada. O Edit Labs (decupagem e cortes) só entra como opção quando houver Higgsfield.
23. **Variações** (Q41): na decupagem, a opção "tirar também cortes verticais" cria vídeos verticais filhos, com o mesmo material. Nos dois jeitos de criar, a opção "3 versões com ganchos diferentes" gera vídeos irmãos que mudam só o começo.
24. **Banco de assets** (Q42): banco do perfil, compartilhado entre os canais. Imagens, ícones, trechos e músicas usados num vídeo entram com etiquetas (tema, canal, tipo), origem e licença, classificados pelo Claude. Antes de baixar ou gerar, os pedidos procuram no banco. Cada vídeo registra os assets que usou, para os créditos.

### Modelo de dados (banco)

- perfil: id, nome, pasta do estúdio, voz padrão, pasta de configuração do Claude, criado em. A chave do YouTube não vai para o banco: fica em `perfis/<id>/youtube.json` na pasta de dados (tarefa 11).
- nicho: id, perfil, nome, pasta.
- canal: id, nicho, número, nome, canal modelo (link e dados), formato, estilo, voz, pasta, o canal no YouTube (link, id e a lista de envios, tarefa 11).
- vídeo: id, canal, número, título, pauta de origem, pasta.
- etapa: id, alvo (nicho, canal ou vídeo) e id do alvo, número, estado, versão, início, fim, mensagem de erro.
- aprovação: etapa, decisão, comentário, data.
- pergunta: id, etapa, conteúdo, respostas, estado.
- item da fila: id, perfil, etapa, posição, estado, criado em, caminho do log.
- métrica (em arquivos na pasta do vídeo, como os demais resultados das etapas; tarefa 11): `publicacao.json` com o link, o código do vídeo no YouTube, retenção e taxa de cliques com o histórico de cada vez que foram digitadas, e a decisão; `metricas.json` com as leituras, cada uma com a data e o código do vídeo lido.
- cota do YouTube (em arquivo na pasta de dados do perfil, `perfis/<id>/cota.json`): dia no horário do Pacífico e unidades gastas.
- conta do Claude: id, nome, e-mail, pasta de configuração, bloqueada até, último aviso de limite; ordem das contas por perfil.
- vídeo derivado (tarefa 24): `pai_id`, `relacao` ("vertical" ou "gancho"), `variante` (o id do corte, "V01") e `formato_proprio` (o corte vertical de um canal Longo).
- material: os arquivos em `material/` do vídeo (não no banco). O que a etapa 6M mediu (tipo, arquivo, duração, resolução, se tem fala) fica em `material/inventario.json`, e as falas com o tempo de cada palavra em `material/transcricoes/`.
- asset: id, perfil, arquivo, tipo, etiquetas, origem, licença; uso: asset, vídeo.

### Contrato da API (recursos)

Perfis; nichos do perfil; canais do nicho; vídeos do canal; etapas de um alvo, com as ações rodar, refazer, aprovar e reprovar; perguntas, com a ação responder; fila, com as ações listar, pausar, retomar e tirar item; vozes do VoiceStudio e amostra; estilos; programas, com as ações verificar e instalar item; atualizar, com as ações ver novidades e aplicar; sistema, com as ações escolher pasta, abrir pasta, abrir terminal, abrir link e fechar painel; eventos ao vivo; sinal de vida; contas do Claude, com as ações entrar (abre o terminal de login numa pasta neutra), liberar (quando você sabe que o limite renovou) e ver situação; terminal do canal e do vídeo; material do vídeo, com as ações enviar arquivo por tipo e listar; banco de assets, com as ações buscar e etiquetar. Os tipos TypeScript da tela são gerados a partir do OpenAPI do servidor.

## Decisões de teste

- **Um ponto de teste só: a API HTTP do servidor**, mais o canal de eventos. Os testes fazem o que o usuário faria na tela e conferem as respostas da API e o que apareceu no disco, num diretório temporário. Não testam funções internas.
- O servidor é montado por uma função que recebe os adaptadores dos programas de fora. Nos testes, cada adaptador é trocado por uma versão falsa:
  - VoiceStudio: um servidor HTTP falso que responde vozes, fala e transcrição, como o usado para testar o Short 01.
  - Claude: um executável falso que, conforme o cenário, grava os arquivos esperados da etapa, grava um arquivo de perguntas ou falha.
  - Motores: rodam de verdade no modo de teste, num projeto mínimo (marcados como lentos), e são falsos nos demais testes.
  - YouTube e yt-dlp: respostas gravadas.
  - Sistema Windows: falso, registrando o que foi pedido (pasta escolhida, link aberto, anti-suspensão ligada ou desligada).
- O que cobrir pela API:
  - perfis isolados entre si;
  - criação e numeração de pastas e limpeza de nomes;
  - recusa de caminho fora do estúdio;
  - máquina de etapas com aprovações e reprovação com comentário;
  - perguntas e retomada;
  - fila: um por vez, pausa, retomada, item interrompido e fila pausada ao reiniciar o servidor com o mesmo banco;
  - anti-suspensão ligando e desligando;
  - desligamento sem sinal de vida;
  - cota do YouTube;
  - trava de tipo único do documentário;
  - migração sobre uma pasta de origem de mentira, conferindo que a origem não mudou;
  - segurança: chamada sem token, `Host` estranho e `Origin` estranho recusados, e chave mascarada nas respostas.
- Tela: sem teste próprio. Os tipos gerados do OpenAPI quebram a compilação quando a API muda. A compilação e a checagem de tipos rodam junto com os testes.
- Windows real: uma lista de verificação manual no pcprincipal (atalho, janela do Chrome, janela de pastas, winget com permissão, anti-suspensão, Git Credential Manager, "Abrir no terminal", VoiceStudio de verdade, NVENC), conferida antes de declarar a versão 1 pronta. O primeiro teste completo é o Short 02 feito pelo painel (o Short 01 foi renderizado fora dele em 07/11).
- Exemplos de testes que já existem: nenhuma suíte de testes. O modo `--teste` do motor do mapa e o VoiceStudio falso do Short 01 são o ponto de partida.
- Ferramentas: pytest com o cliente de teste do FastAPI, para o servidor; tsc e build do Vite, para a tela.

## Fora do escopo (versão 1)

- Estilo 3 (desenho no estilo History In Bold) e o ComfyUI: ficam para a versão 2.
- Envio ao YouTube pela API e retenção e cliques automáticos pelo YouTube Analytics: versão 2, ou a decidir.
- Qualquer conteúdo do nicho Bíblia.
- Usar de outro computador ou pela rede, senha nos perfis, versão para celular.
- Rodar o painel no Linux ou no Mac, que servem só para desenvolvimento.
- Cortes de podcast e decupagem do Edit Labs.
- Baixar música automaticamente (o painel usa o que estiver na pasta de música do canal) e botões para abrir no Premiere ou no CapCut (o "Abrir pasta" cobre isso).
- Qualquer coisa que ligue com o Windows ou rode com o painel fechado.

## Notas

- A fila única segue a decisão da Q11. Se ela ficar lenta porque as etapas do Claude (que não usam a placa) esperam o render, a saída é uma segunda faixa só para o Claude. Isso pede uma conversa antes.
- A partir de 01/02/2027, canal novo só de Shorts precisa de 1.000 inscritos e 20 milhões de views em 90 dias para monetizar. Vale como lembrete no placar dos canais verticais.
- A voz clonada exige marcar "conteúdo alterado ou sintético" no envio. O pacote de publicação lembra disso em todo vídeo.
- O motor do mapa já cai para a CPU quando o NVENC falha. O painel mostra isso no log como aviso, porque a qualidade e o tempo mudam.
