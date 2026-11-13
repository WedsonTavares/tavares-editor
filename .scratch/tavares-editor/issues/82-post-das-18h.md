# 82: o post das 18h no pacote

**O que construir:** pedido do Wedson em 13/11, olhando a aba Posts do Lupa no Mapa: "posto o vídeo às 11, programado, e às 18 crio um post ou enquete, pra tentar chamar pro vídeo das 11 de novo e pegar o público da noite". Depois: "pesquise o uso e crie conforme o uso do post, com validação e SEO", "todos [os canais], inclusive os futuros" e "já deixe ali uma orientação pra programar o vídeo para as 11 e o post para as 18".

**Status:** done (13/11)

**O que a ajuda do YouTube diz** (support.google.com/youtube/answer/9409631 e 7124474, lidas em 13/11):
- o post aparece na aba Posts do canal, no início e nas inscrições de quem acompanha, e quem é inscrito pode receber notificação;
- os tipos são texto, imagem, enquete com texto, enquete com imagem, teste e vídeo;
- a enquete com texto tem até 4 respostas de até 65 caracteres;
- o teste tem até 4 respostas de até 80 caracteres, uma certa, e a explicação até 500;
- o post pode ser programado no computador: na seta ao lado de Postar, escolha "Programar post", com data, hora e fuso;
- há um limite de posts por canal em 24 horas, mas a ajuda não diz o número.

**O que foi feito:**
- [x] **No pedido do pacote** (vale para todos os canais): o `post` em `pacote.json`.
  - Um "teste" com a pergunta que o vídeo responde, a palavra-chave principal do título, de 3 a 4 respostas e só uma certa. A explicação confirma a resposta sem entregar o resto e chama para o vídeo de hoje.
  - Se a pergunta não tem resposta certa, o post vira uma "enquete".
  - O post vai sem link e sem hashtag, e o texto passa pelo humanizer.
- [x] **Validação** (`pacote.PostDaNoite` e `pacote.problema_do_post`): os limites do YouTube e a palavra-chave principal do vídeo, sem ligar para acento ou maiúscula.
  - Se o post vier errado, volta ao Claude uma vez, na mesma conversa.
  - Se continuar fora dos limites, fica de fora com um aviso. Se só faltar a palavra-chave, fica como veio, também com aviso.
  - O post nunca barra o título, a descrição e as capas.
- [x] **Na aba Pacote:** o bloco "Post das 18h", com o passo a passo para programar o vídeo às 11:00 e o post às 18:00 (horário de Brasília) e cada campo com o botão Copiar. Os lembretes dizem os dois horários; o pacote antigo, sem post, lembra só o vídeo às 11h.
- [x] **O que não muda:** título, descrição, tags, capas e comentário fixado; o pacote antigo continua valendo; o painel continua sem enviar nada ao YouTube (Q25).

**Não feito, de propósito:** o post das 9h, antes do vídeo. Ele não pode levar ao vídeo, que ainda não saiu, e chega a poucos inscritos. A ajuda também não diz quantos posts por dia o YouTube aceita.

Testes: `tests/servidor/test_post_das_18h.py`.
