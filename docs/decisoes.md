# Tavares Editor: decisões

Resumo das rodadas 1 a 3 de perguntas (07/11/2026). Entre parênteses, a pergunta que decidiu cada ponto. Este arquivo é a base da especificação (to-spec).

## Onde e como roda

- Servidor local no PC de produção (pcprincipal), com a tela no navegador. Abre por um atalho na Área de Trabalho, numa janela própria: o Chrome em modo aplicativo (o Edge fica de reserva), sem barra de endereço. (Q1, Q24)
- Tecnologia: Python (FastAPI), React com TypeScript (Vite), SQLite e as próprias pastas. (Q2)
- O painel só trabalha com a janela aberta. Minimizar não atrapalha. Enquanto a fila anda, ele não deixa o PC suspender. Se você fechar a janela com vídeo na fila, ele pergunta antes; se confirmar, pausa a fila e desliga o servidor. Quando você abrir de novo, a fila espera você clicar em Retomar. Nada liga com o Windows e nada fica rodando escondido. (Q24, Q8)
- Código: desenvolvido no Linux, guardado no repositório privado https://github.com/WedsonTavares/tavares-editor, com commits sem coautor. No Windows, o instalador baixa o painel do GitHub, e o botão "Atualizar" mostra o que mudou antes de trazer a versão nova. (Q23)
- Instalador: confere o que falta e instala pelo winget, pedindo permissão para cada item: Python 3.12, FFmpeg, Node, Git com Git Bash, yt-dlp, Deno e Claude Code. Instala as skills fabrica-videos-dark, humanizer e mattpocock. Se o VoiceStudio não estiver instalado, só avisa. O Edit Labs só é instalado quando você ligar um estilo dele. (Q8)

## Visual

- Tema escuro de editor de vídeo, parecido com o CapCut e o Premiere só na interface (cores, painéis, densidade): Estúdio à esquerda, Monitor no centro, Inspetor à direita e a Fila embaixo, como uma linha do tempo. Cores e medidas estão na especificação. (pedido de 07/11)

## Perfis

- Ao abrir, o painel pergunta "Quem está usando?": um perfil para você, outro para sua esposa. Os dois usam o mesmo PC e não há senha. (Q12)
- Cada perfil tem a própria pasta, os próprios nichos e canais, voz padrão e chave do YouTube. Um perfil não vê o que é do outro. (Q12)
- **Contas do Claude em rodízio** (substitui a Q13): a tela "Contas do Claude" lista as três assinaturas (Wedson, Wedson 81 e Dini), cada uma com o login numa pasta própria e o histórico de conversas compartilhado. Quando a conta da vez bate no limite, o painel guarda até quando ela fica bloqueada (o horário que o Claude informa) e continua a mesma etapa na próxima conta, sem perder o contexto. Com todas no limite, a etapa espera a primeira que libera, e a fila segue com o que não usa o Claude. O "Abrir no terminal" também usa a conta livre da vez. A ordem padrão é Wedson → Wedson 81 → Dini, e o Wedson disse que a ordem tanto faz, desde que o contexto de cada pasta e a continuidade do trabalho nunca se percam. (Q31 a Q34)
- Programas, motores e a fila são compartilhados, porque a placa de vídeo é uma só. Cada item da fila mostra de qual perfil é. (Q11, Q12)

## Organização das pastas

- A ordem é Nicho → Canal → Vídeo. A pasta do perfil é escolhida quando o perfil é criado, pela janela de pastas do Windows. A sugestão é `Área de Trabalho\Tavares Editor\estudio\<perfil>`. (Q4, Q14)
- Ao criar um nicho, a pasta já vem preenchida dentro da pasta do perfil, e dá para trocar. O nicho fica só com o nome. Canais e vídeos são numerados na ordem em que forem criados: `<Nicho>\01 - <Canal>\videos\01 - <título>\`. (Q4, Q14)
- Cada canal guarda o canal gringo que serve de modelo, o formato (Vertical para Shorts, Reels e TikTok, ou Longo), o estilo e a voz. (Q4, Q15, Q16)
- O que vai para o painel: só o Canal 2, no seu perfil. Fica no nicho "História e impérios em mapas", canal "01 - Roma em Mapas", com o motor, o Short 01 e as pautas 02 a 06. Os arquivos são copiados e a "Videos Dark Tavares" fica intacta. Nada da Bíblia por enquanto. O perfil da sua esposa começa vazio. (Q9, Q18, Q27)

## Etapas

- Do canal: 1 Minerar, 2 Filtrar, 3 Micropúblico, 4 Dissecar o formato, 5 Pautas. (Q5)
- Do vídeo: 6 Roteiro (com humanizer), 7 Quadro-chave do estilo, 8 Narração, 9 Montagem, 10 Ajustes, 11 Pacote de publicação, 12 Métricas e decisão. (Q5)
- Você aprova em cinco pontos: canal escolhido, pautas, roteiro, quadro-chave e vídeo final. Além disso, confirma a voz a cada narração, com um clique. (Q5, Q15)
- Pedido do Wedson em 07/11 ("a voz e a edição têm de sair perfeitas"): a narração e o vídeo final passam por conferência automática. Uma parte que continua ruim depois de refeita uma vez, ou que não deu para transcrever, faz a narração parar para você ouvir. É uma parada a mais, que só acontece quando a conferência acha problema.
- As etapas que exigem raciocínio rodam no Claude Code (`claude -p`), com a assinatura e as skills. O progresso aparece ao vivo, o botão "Abrir no terminal" abre o terminal na pasta da etapa, e o "Copiar pedido" fica de reserva. (Q3)
- Quando o Claude precisa de uma decisão sua, a etapa para e o painel mostra a pergunta num formulário, no formato do grilling e com a recomendação. A etapa continua quando você responde. O grilling também conduz a criação do canal e as pautas. (Q20, Q21)
- A fila produz um vídeo por vez, fica visível e tem pausar e retomar. (Q11)
- Decisão técnica de 07/11 (tarefa 04): os eventos ao vivo usam espera longa (a tela pergunta "o que aconteceu depois do evento N?" e a resposta espera até 25 s), em vez de Server-Sent Events. O resultado para a tela é o mesmo. É mais simples de testar, continua funcionando com a janela minimizada e é acordado na hora quando o painel fecha.

## Pedidos do Wedson no primeiro uso (08/11)

- Nicho em dois caminhos: escolher uma pasta que já existe (vira o nicho sem mudar nada dentro) ou criar um nicho novo. No novo, o painel pergunta se você já tem a referência ou se quer a pesquisa dos nichos aquecidos das últimas 3 semanas; sem nome nem tema, é a pesquisa geral.
- Apagar nicho, canal e vídeo criados errado, com confirmação. A pasta vai para a Lixeira do Windows (dá para recuperar) ou fica onde está; a pasta que já era sua antes do painel nunca vai para a Lixeira.
- Tela sob medida no monitor 2K: divisórias arrastáveis, barra enxuta e Configurações com Atualizar, Programas, Contas do Claude, Chave do YouTube, Tamanho da tela e Trocar perfil.
- Conversa no Inspetor (proposta aceita pelo Wedson, tarefa 26): pedir correções e melhorias e conversar com o Claude de criação ali, junto com as perguntas que o próprio Claude faz.
- Como a Conversa funciona (tarefa 26, decidido na implementação): dois botões separados. "Perguntar" só tira a dúvida: o Claude lê os arquivos do vídeo e do canal e responde, sem mudar nada. "Pedir correção" escolhe a etapa e ela roda de novo uma vez, já com o pedido: a que espera aprovação é reprovada com ele, e a já feita é refeita com ele (a versão anterior vai para `versoes/`). Mensagem nenhuma reprova sozinha. A narração não muda por texto (as partes são refeitas na aba Narração) e a montagem muda pela etapa Ajustes e vídeo final. As perguntas do Claude no meio de uma etapa, as suas respostas e os reprovados pelo botão também aparecem na conversa. Tudo entra no `CONTEXTO.md`; com uma etapa rodando, a nota espera a etapa terminar.
- Começar e retomar (tarefa 27, pedido depois do primeiro uso): o vídeo começa pelo canal escolhido no Estúdio, em "Pautas para fazer" ("Criar e começar" cria o vídeo com os fatos da pauta e põe o roteiro na fila) ou por um título livre. A fila continua abrindo pausada (Q24); o painel avisa onde a etapa está parada e põe o Retomar ao lado. A barra de cima mostra o nome do perfil no lugar do nome do painel.
- A história é a do original (tarefa 28, pedido do Wedson): o roteiro de um vídeo modelado reconta a história do vídeo do canal modelo, com os mesmos fatos, na mesma ordem, o mesmo gancho, a mesma virada e o mesmo fecho, em português e com outras palavras, sem tradução ao pé da letra; os fatos são conferidos em fonte. O visual pode ser mais flexível, dentro do estilo do canal. Para isso o painel lê, pelo yt-dlp, a legenda do vídeo original (sem baixar o vídeo), além das listas da mineração (Q7, Q17).
- Perguntas pela Conversa (tarefa 29, pedido do Wedson): o Claude pergunta antes de decidir uma escolha que muda o vídeo e que os arquivos não decidem (gancho, fecho, fato não confirmado, duração, tom), numa rodada só de até 4 perguntas, sempre com a recomendação. As respostas ficam na Conversa do vídeo, sem janela por cima.
- Etapas do canal (tarefa 13): as etapas 3, 4 e 5 rodam no canal pela mesma fila dos vídeos. Ao criar um canal, "Estudar o canal modelo agora" (marcado) põe a 3 na fila, e a 4 entra quando a 3 termina; a 5 só roda no clique ("Gerar 15 pautas novas"), antes de cada lote. A aprovação 2 é pauta por pauta, e um lote novo substitui as pautas ainda não revisadas do anterior. A pauta numera como o vídeo que vai sair dela.
- Fila por vídeo (pedido do Wedson em 08/11): com um vídeo ou canal escolhido, a Fila mostra só os blocos dele ("Ver todos" mostra a fila inteira); de cada etapa, só a rodada mais nova.
- Regra pela Conversa (tarefa 32, pedido do Wedson; o lugar das regras gerais foi decidido na implementação, a confirmar com ele): um pedido como "toda vez faça X" vira uma proposta com Aprovar e Descartar, e o Claude da Conversa continua só lendo. A regra do canal entra numa versão nova da skill do canal, na seção "Regras pedidas na Conversa", que é do painel: as etapas 4 e 12 não mexem nela, e ela não conta na revisão dos 30 dias (Q36). A regra geral entra em `skills/fabrica-videos-dark/regras-aprovadas.md`, e não dentro do `SKILL.md`, porque o botão Atualizar para quando um arquivo do Git muda no PC. A `SKILL.md` manda ler esse arquivo, e o painel copia as regras em todo pedido de vídeo e de canal. Para tirar uma regra hoje: a do canal volta pela versão anterior em `skill/versoes/`, e a geral sai apagando a linha no arquivo.
- Qualidade do vídeo (pedido do Wedson em 09/11, tarefas 33 a 37): "no fim o sistema deve cuspir um vídeo de boa qualidade, sincronizado, com as transições corretas, desenhos e coisas que façam sentido". Nenhuma regra é retirada para dar liberdade à IA; o que muda é ela ver o que faz e ter as ferramentas certas. A IA pode acessar o vídeo original de referência (muda a tarefa 28, que só lia a legenda): o vídeo é baixado em resolução baixa, só como referência, e nunca entra na montagem. Se a IA sentir falta de um recurso, ela pode pegar na internet (pedido do Wedson em 09/11): ícone do game-icons.net, que o painel baixa para a pasta do vídeo ("autor/nome", mesmo estilo e mesma licença CC BY 3.0 dos ícones do motor), e coordenadas para desenhar contornos. Imagem de outro estilo continua fora do mapa (um estilo só).
- Decisão técnica (tarefa 12): a pesquisa de nichos roda ao lado da fila, com um processo do Claude só dela e o mesmo rodízio de contas. A fila é de vídeos e da placa de vídeo; a pesquisa não usa a placa.

## Contexto, regras do canal e frescor (rodada 5)

- Cada pasta (nicho, canal, vídeo) tem um `CONTEXTO.md` no formato do `handoff`: decisões, aprovações, estado e próximo passo. Toda etapa do Claude lê esse contexto antes e atualiza depois, então trocar de conta, sessão ou PC não perde nada. (Q35, e a exigência da Q32) Mudança de 10/11 (tarefa 55, pedido do Wedson): cada vídeo começa do zero. As etapas de um vídeo leem o CONTEXTO.md do próprio vídeo e, do canal, só a skill do canal e as regras aprovadas; o diário do canal e os roteiros de outros vídeos não entram. Só a etapa 12, que propõe a skill nova, lê o diário do canal.
- O que a etapa 4 aprende do canal modelo vira a skill do canal, com versões. Todo vídeo segue essa skill, e um vídeo validado propõe atualizá-la. (Q36)
- Ressalva do Wedson na Q36: o que viraliza muda muito rápido. Por isso, a mineração vale 7 dias e depois avisa que está desatualizada. Antes de cada lote de pautas, o painel confere o que mais cresceu no nicho nos últimos 7 dias, com os números do dia. Uma regra do canal com mais de 30 dias sem vídeo validado vai para revisão. (Q36)

## Vídeo a partir do meu material (rodada 5)

- "Novo vídeo" pergunta o jeito: a partir de uma pauta (criação automática) ou a partir do meu material. Um não afeta o outro, e os dois terminam em ajustes, vídeo final, pacote e métricas. (Q37)
- O vídeo ganha a pasta `material/`, com as subpastas `gravacoes`, `audios`, `fotos`, `musicas` e `outros`. Na tela há um campo de arrastar para cada tipo. (Q38)
- Etapas próprias: Material (transcrição com o tempo de cada palavra), Decupagem (aprovação), Quadro-chave (aprovação) e Montagem. O material pode misturar câmera, tela, áudio, fotos e vídeos, com enquadramento pelo rosto no Vertical. (Q38, Q39: só nesse jeito de criar)
- Motor de edição próprio e grátis: FFmpeg, VoiceStudio, Claude e OpenCV, com saída em 1080p NVENC e a timeline do Premiere. O Wedson não soube escolher, e a decisão seguiu a regra de não gastar sem perguntar. O Edit Labs (pago, via Higgsfield) fica como opção futura. (Q40)
- Opções "tirar também cortes verticais" e "3 versões com ganchos diferentes". (Q41)
- Como as duas opções funcionam (respostas do Wedson em 08/11, tarefa 24):
    - os cortes verticais de um Longo ficam no mesmo canal (o YouTube publica Shorts no mesmo canal), numerados em seguida, e usam o mesmo material do vídeo de origem, sem copiar;
    - as 3 versões de gancho nascem do vídeo pronto: o Claude reescreve só o começo, só o começo é narrado e montado de novo, e cada versão passa pela aprovação;
    - o botão "Fazer 3 versões de gancho" aparece depois do vídeo final aprovado, para não gastar montagem com um vídeo que ainda vai mudar.
- Banco de assets do perfil, classificado, com origem e licença, reaproveitado em qualquer canal. (Q42: "com opção de reaproveitamento futuro")

## Ferramentas de cada etapa

- humanizer: roteiro, título, descrição e tags. (Q21)
- VoiceStudio: lista de vozes (`GET /profiles`, com a amostra em `/profiles/<id>/audio`), narração e tempo de cada palavra (o WhisperX roda dentro dele). (Q15, Q21, Q22)
- Mineração: as duas buscas juntas, a YouTube Data API (chave grátis, que também confirma os números) e a busca interna do YouTube pelo yt-dlp, com o filtro "Shorts deste mês". Sem chave, ou quando acaba a cota do dia, a mineração continua só pelo terminal. (Q7, Q17)
- Edit Labs AI: faz a montagem nos estilos 4 a 7 e só funciona com o Higgsfield conectado. O código dele não é copiado, porque o repositório não tem licença. (Q16, Q22)
- ComfyUI, na versão 2: FLUX.1 schnell para as imagens, BiRefNet para o recorte de fundo e Wan 2.2 para vídeo, se algum estilo pedir. (Q22)
- Música: a Biblioteca de Áudio do YouTube, guardada na pasta `musica\` do canal. (Q22)
- Claude (11/11, tarefa 66): sempre o Opus 5.5, em toda chamada, sem cair para outro modelo. Esforço xhigh nas etapas que decidem a qualidade (micropúblico, formato, pautas, roteiro, quadro-chave, decupagem, ajustes e métricas) e medium nas simples (pacote, Conversa, pesquisa de nichos). O teto é o Opus 5.5 em xhigh. O log de cada etapa registra o modelo, o esforço e, se outro modelo responder, um aviso.

## Estilos

| # | Estilo | Formato | Quando |
| --- | --- | --- | --- |
| 1 | Mapa ilustrado (motor do Short 01) | Vertical | Versão 1 |
| 2 | Documentário com imagens do Wikimedia, com trava de um tipo de imagem só | Longo | Versão 1 |
| 3 | Desenho ilustrado no estilo History In Bold (ComfyUI) | Vertical e longo | Versão 2 |
| 4 | Edit Labs: colagem histórica | Vertical | Aparece na lista; liga com o Higgsfield |
| 5 | Edit Labs: explicador Vox | Vertical | Aparece na lista; liga com o Higgsfield |
| 6 | Edit Labs: documentário de arquivo | Vertical | Aparece na lista; liga com o Higgsfield |
| 7 | Edit Labs: colagem com camadas | Vertical | Aparece na lista; liga com o Higgsfield |

Ficaram fora da lista os cortes de podcast e a decupagem: os dois precisam de vídeo gravado, e cortar vídeo dos outros vai contra a regra da Fábrica. (Q6, Q16)

## Publicação e métricas

- Versão 1: o envio é manual. O painel monta o pacote (vídeo, capa, título, descrição, tags e o lembrete de "conteúdo alterado ou sintético"), com botões para copiar cada campo e um que abre o YouTube Studio na página de envio. O envio pela API fica para a versão 2, sempre com o seu clique final. (Q25)
- Métricas: views, curtidas e comentários chegam pela chave grátis, colando o link do vídeo. Retenção e taxa de cliques são dois campos que você preenche olhando o Studio. Escalar ou descartar segue a regra da Fábrica: testar de 10 a 15 vídeos antes. (Q26)

## Ordem do trabalho

1. Painel e pastas organizadas.
2. Short 02, já feito pelo painel, como primeiro teste. O Short 01 previsto na Q19 foi renderizado fora do painel em 07/11 e entra na migração como vídeo pronto. (Q10, Q19)

## Para a versão 2

- ComfyUI e estilo 3.
- Envio ao YouTube pela API.
- A ver: retenção e cliques automáticos pelo YouTube Analytics (pede o login do Google no canal).
