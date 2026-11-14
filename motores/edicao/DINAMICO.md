# Material dinâmico: as regras de qualidade e os campos do roteiro

O estilo do perfil da Edilaine (tarefas 102 a 105): vídeo feito com o material dela (gameplay, voz, apresentadora, sons e emojis), com a qualidade que a v3 do vídeo do Hookshot provou (pasta `Desktop\Edilaine Tavares`, registro de versões do vídeo `2026-11-12_ocarina-hookshot`). Vale junto com a referência do roteiro de edição (ROTEIRO.md); a skill do canal acrescenta o que é só do canal.

## O ritmo

- **Gancho:** a frase mais forte no primeiro segundo, sobre a imagem mais bonita do material. Nada antes do gancho: nem vinheta, nem "fala, galera", nem logo.
- **No Short, cada palavra do gancho tem a sua imagem.** Na v3, "dá uma olhada nesse visual" foi o Link de perto, "iluminação" os raios de luz, "texturas" as trepadeiras e "fluidez dessa água" a água.
- **Algo novo na tela:**
  - no Short, a cada 2 a 3 segundos (corte, zoom, cartão, emoji);
  - no vídeo longo, a cada 3 a 5 segundos;
  - nenhum trecho de gameplay passa de 10 segundos sem fala, número na tela ou efeito.
- **Cortes nas pausas da voz:** sempre no começo de uma frase, pelas transcrições (o tempo de cada palavra), nunca no meio de uma palavra.
- **Respirações e silêncios saem.** Fica só o silêncio de propósito, para destacar uma imagem.
- **Espera no vídeo** (instalação, carregamento): acelere ou corte.

## A imagem

- **A imagem de cada frase:** escolha olhando as folhas da gameplay (`material/folhas/`, uma miniatura a cada 2 s, com o tempo no arquivo). Pegue a cena que mostra o que a fala diz, no segundo exato. Depois da decupagem, você confere tudo na folha da edição.
- **O que nunca aparece:** a janela do OBS, a área de trabalho e o cursor do mouse. Corte o começo e o fim de cada gravação até o jogo estar em tela cheia.
- **Cartão (`textos`):** só nos pontos cruciais. São eles a promessa, o número que importa ("120 FPS"), a configuração e a pergunta para os comentários.
  - O cartão nunca cobre nem disputa espaço com texto do jogo: diálogo, nome de área, menu, HUD ou contador. Antes de pôr, confira a imagem embaixo; se tiver texto, mude a posição ou troque a imagem.
  - O cartão nunca afirma o que a gravação não mostra. A resolução, o modo do DLSS e o frame generation se conferem no menu gravado.
- **Em cena de menu:** dê zoom na linha que a voz cita, em vez de pôr texto por cima.
- **Elemento do canal** (like, coração): nunca em cima de caixa de diálogo do jogo. Escolha outro momento ou outra tomada.
- **Emojis:** com moderação, para reforçar a reação ("🔥" no número, "😱" na surpresa), sem cobrir o que importa.
- **No Short** (vertical), a gameplay deitada vira vertical pelo apoio em tela cheia, com o `"foco"` onde a ação está. A apresentadora, quando aparece, fica na metade de baixo (o layout `"cima"` do apoio).

## O som

- **A voz manda.** O som do jogo entra por baixo dela (`"som"` do apoio, de 0,1 a 0,25). A música do canal é contínua e baixa, e o painel abaixa sozinho quando há fala.
- **Efeitos sonoros (`sons`):** de 3 a 5 a cada 30 segundos.
  - Use o whoosh na troca de assunto, o pop no número, o ding no item, e os sons da marca do canal nos momentos dela.
  - Use os da mídia comum (`comum/efeitos_sonoros/…`).
- **Clipe sem som** (menu, vinheta): o som do jogo sai e volta em rampa curta, nunca corta seco.

## A marca do canal (da mídia comum, `comum/marca_do_canal/…`)

- **Entrada:** depois do gancho, a vinheta do canal, curta (de 2 a 4 s; use só o melhor pedaço do arquivo), entrando com `"transicao": "flash"` e com o som da marca.
- **Pedido de like:** um só por vídeo, logo depois do resultado principal, com a pausa curta de respiro. A fala para durante o pedido.
  - No canal de Zelda é a caixa da Navi com o "Hey! Listen!", o modelo B aprovado.
  - A caixa é um vídeo com fundo transparente de 3,6 s na marca do canal: `like_navi_em_pe.mov` no Short e `like_navi_deitado.mov` no vídeo longo. Ela entra como apoio em `"tela-cheia"` por cima da gameplay, com `"dur": 3.6`.
  - Junto vai o som `comum/efeitos_sonoros/zelda-navi-listen.mp3` no mesmo instante, o áudio original, sem mexer.
- **Fechamento:**
  - no vídeo longo, o último plano com o coração e o som do coração, e depois o "Obrigada por assistir" como tela final (os últimos 15 a 20 s servem aos elementos de fim de vídeo do YouTube);
  - no Short, sem tela final.
- **Transições:**
  - `"flash"` nos momentos de Zelda e do canal (a vinheta, a Navi, o coração);
  - `"preto"` para entrar por uma porta;
  - corte seco no resto.

## O fim: o laço

- **No Short:** o último plano é o mesmo ângulo do primeiro, e a última frase pede a primeira, para o vídeo recomeçar sem a pessoa perceber.
- **No vídeo longo:** a frase final repete a abertura sobre o mesmo plano, e depois vem a tela final.

## A legenda

- **No Short:** a legenda palavra por palavra (`"legenda": true`), sempre acima da caixa de diálogo do jogo. Use `"altura"` no objeto da legenda quando o diálogo do jogo fica embaixo.
- **No vídeo longo:** sem legenda corrida (`"legenda": false`), porque ela briga com os textos do jogo. Ficam só os cartões.

## Os campos do roteiro de edição deste estilo

Os campos abaixo são opcionais; quem põe `fps` e `altura` é o painel, pelo bruto (não escreva).

- **Mídia comum:** o arquivo que começa com `comum/` vem da mídia comum do perfil, a pasta `04_midia_comum` do estúdio: a marca do canal, os efeitos sonoros, os emojis e as músicas. A lista, com a duração de cada arquivo, vem no pedido.
- **`transicao`** no trecho: `"corte"` (o padrão), `"flash"` ou `"preto"`.
- **`sons`** no trecho:
  - o formato é `[{"arquivo": "comum/efeitos_sonoros/whoosh.wav", "em": 0.0, "volume": 0.8}]`;
  - o `em` conta do começo do trecho, e o som toca por cima da fala.
- **`textos`** no trecho:
  - o formato é `[{"texto": "120 FPS no meu PC", "destaque": "120 FPS", "em": 1.0, "dur": 2.5, "posicao": "alto"}]`;
  - sai em maiúsculas, branco com contorno preto, e o `destaque` em amarelo;
  - entra com um pulinho;
  - a `posicao` é `"alto"` (o padrão), `"meio"` ou `"baixo"`.
- **`emojis`** no trecho:
  - o formato é `[{"emoji": "🔥", "em": 0.5, "dur": 1.2, "x": 0.8, "y": 0.25, "tam": 0.16}]`;
  - o emoji é o caractere em `emoji`, ou uma imagem PNG em `arquivo` (`comum/emojis/navi.png`);
  - `x` e `y` são o centro, em fração da tela (0 a 1), e `tam` é a largura, em fração da largura da tela.
- **No apoio:**
  - `"som"`, de 0 a 1: o som do jogo por baixo da voz; 0 é mudo, o padrão;
  - `"foco"`, de 0 a 1: onde fica o corte da gameplay deitada no vídeo vertical; 0,5 é o meio, o padrão.
