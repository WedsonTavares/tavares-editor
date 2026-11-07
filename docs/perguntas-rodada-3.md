# Tavares Editor: rodada 3 de perguntas

Nasce das respostas da rodada 2. Responda "sim" para aceitar todas, ou o número com a mudança.

❓ **Q22 – Opções grátis (o seu pedido na Q21)**: das ferramentas da Q21, só o Edit Labs depende de algo pago, o Higgsfield. As outras já são as melhores opções grátis que encontrei: o VoiceStudio já usa por dentro o WhisperX para medir o tempo de cada palavra, e o humanizer e as skills do mattpocock são livres. A troca grátis que compensa é o **ComfyUI na sua placa**, que faz nos nossos estilos o papel do Higgsfield:

- imagens: FLUX.1 schnell (licença livre, com uso comercial liberado), ou outro modelo livre que acerte melhor o estilo no teste do quadro-chave;
- recorte de fundo: BiRefNet;
- clipe curto de vídeo, só se algum estilo pedir: Wan 2.2 (mais lento, alguns minutos por clipe).

É o mesmo ComfyUI do estilo 3 (History In Bold): uma instalação serve para os dois. O Edit Labs continua como opção paga. O repositório dele não tem licença, então não posso copiar o código para o painel e trocar o Higgsfield pelo ComfyUI.

Música, também grátis: a Biblioteca de Áudio do YouTube, que não gera reclamação de direitos. O painel usa o que estiver na pasta `musica\` do canal.

➡️ Sim: o ComfyUI entra na versão 2, junto com o estilo 3.

---

❓ **Q23 – Como o código chega ao Windows**: eu desenvolvo aqui no Linux, e o Windows recebe o código por um repositório privado no GitHub (grátis). O GitHub desta máquina já está ligado à conta `tavareswedson81-hub`. O instalador baixa o painel, e o botão "Atualizar" puxa a versão nova, mostrando antes o que mudou. Eu peço a sua confirmação antes de criar o repositório e antes de cada envio.

➡️ Sim: repositório privado `tavares-editor` na conta `tavareswedson81-hub`.

---

❓ **Q24 – Fechar o painel com a fila andando**: o painel abre numa janela própria (Edge em modo aplicativo, sem barra de endereço). Se você fechar a janela com vídeo na fila, ele pergunta: "Tem N vídeos na fila. Pausar e fechar?". Ao fechar, a fila pausa e o servidor desliga. Quando você abrir de novo, a fila volta pausada até você clicar em Retomar. Nada fica rodando escondido.

➡️ Sim.

---

❓ **Q25 – Publicação**: o painel não sobe nada para o YouTube. Na etapa 11, ele deixa o pacote pronto: vídeo, capa, título, descrição, tags e o lembrete de marcar "conteúdo alterado ou sintético". Cada campo tem um botão de copiar, e outro botão abre o YouTube Studio na página de envio. Quem sobe o vídeo é você. O envio pela API exige ligar o canal ao painel com o login do Google. Dá para fazer na versão 2, sempre com o clique final seu.

➡️ Sim: envio manual na versão 1.

---

❓ **Q26 – Métricas (etapa 12)**: com a mesma chave grátis da mineração, o painel lê as views, as curtidas e os comentários de cada vídeo publicado. Basta colar o link do vídeo. Retenção e taxa de cliques só saem do YouTube Analytics, que pede o login do Google no canal. Na versão 1, os números públicos chegam sozinhos, e retenção e cliques são dois campos que você preenche olhando o Studio. A decisão de escalar ou descartar segue a regra da Fábrica (testar de 10 a 15 vídeos antes).

➡️ Sim.

---

❓ **Q27 – O que já existe vai para qual perfil**: o motor do mapa e o Short 01 vão para o seu perfil, no nicho "História e impérios em mapas", canal "01 - Roma em Mapas", com as pautas 02 a 06. O perfil da sua esposa começa vazio.

➡️ Sim.

## Respostas do Wedson (07/11/2026)

- Q22: sim.
- Q23: sim. O repositório já existe e está vazio: https://github.com/WedsonTavares/tavares-editor.git. Subir sem coautor.
- Q24: "melhor deixar aberta, né? Não entendi muito bem." Expliquei de novo e o resumo ficou em `docs/decisoes.md`.
- Q25, Q26 e Q27: sim.

Observação: o `gh` desta máquina Linux está logado como `tavareswedson81-hub`, que não enxerga o repositório (deu 404). Resolvido pela chave SSH (`~/.ssh/id_ed25519`), que entra como WedsonTavares e acessa o repositório: o remote é `git@github.com:WedsonTavares/tavares-editor.git`.
