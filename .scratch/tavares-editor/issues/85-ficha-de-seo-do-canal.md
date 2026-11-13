# 85: a ficha de SEO do canal

**O que construir:** pedido do Wedson em 13/11, com o estudo `SEO-YouTube-Lupa-no-Mapa-Completo.md` (na pasta do estúdio).

> "O pacote está muito bom, não quero que mexa no que já está bom, mas dê uma olhada nesse arquivo e crie um ritmo para que, quando criar um novo nicho ou atualizar esse, ele crie o pacote visando essa estratégia. Vai variar, dinâmico conforme o nicho, mas pode replicar a estratégia e o modo de pensar para outros nichos."

**Status:** done (13/11)

## O que o estudo achou nos 3 primeiros vídeos do Lupa no Mapa

- três redações diferentes da frase da marca;
- nenhum vídeo com a linha de inscrição;
- um vídeo sem as tags da marca, sem hashtag e sem fontes;
- um vídeo com hashtag no título;
- nenhum vídeo com playlist ou vídeo relacionado.

A conclusão do estudo: "num canal novo e automatizado, o maior ganho costuma estar em padronizar o que o pacote gera".

## O que foi feito

- [x] **A ficha de SEO do canal** (`servidor/ficha_de_seo.py`; `seo-do-canal.json` na pasta do canal) guarda a parte fixa do pacote:
  - a frase do canal e a linha de inscrição, iguais palavra por palavra em todo vídeo;
  - de 3 a 5 tags fixas;
  - os pilares, com a playlist e a tag de cada um;
  - as hashtags do nicho;
  - a categoria e o idioma do envio.
- [x] **Para replicar em outro nicho:** o primeiro pacote de um canal sem ficha a cria, no campo `ficha` do pacote.json, pelo método do estudo (a promessa com os termos-mãe e os pilares, as tags fixas, os pilares e a categoria dos canais grandes do tema). O painel guarda a ficha, e os pacotes seguintes seguem ela.
- [x] **O pedido do pacote** segue a ordem do estudo:
  - a descrição: o gancho com a palavra-chave, de 2 a 4 frases com os números, a frase do canal e a linha de inscrição, "Fontes:", os créditos e as hashtags sozinhas na última linha, em minúsculas e sem acento;
  - as tags: a palavra-chave e a versão sem acento, as tags fixas, a tag do pilar, até 500 caracteres contando as aspas;
  - o pilar e o vídeo relacionado;
  - o título sem hashtag e com o número concreto.

  A frase do canal e a linha de inscrição não passam pela humanizer, para não mudarem.
- [x] **A conferência pela ficha:** o pacote fora dela volta ao Claude uma vez, na mesma conversa. Se continuar fora, segue com um aviso: a ficha nunca barra o pacote.
- [x] **Na aba Pacote:**
  - a playlist do pilar e o vídeo relacionado, com o botão Copiar;
  - os lembretes do envio: categoria, idioma, "não é para crianças", a playlist, o vídeo relacionado e a troca da descrição e das tags padrão do Studio pelas do pacote.
- [x] **A ficha do Lupa no Mapa** foi gravada com os valores do estudo, os mesmos dos padrões de envio do Studio. Os 5 pilares são Fronteiras estranhas, Lugares isolados, Viagens extremas, Clima e fenômenos e A geografia das notícias.
- [x] **O que não muda:**
  - o pacote de um canal sem ficha segue como antes e só ganha a ficha nova;
  - o título continua sendo o da Embalagem do roteiro;
  - o post das 18h, as capas e o comentário fixado continuam como estavam;
  - o pacote antigo continua valendo;
  - o painel continua sem enviar nada ao YouTube (Q25).

**Fora do pacote**, no estudo e no Studio: as playlists dos pilares ainda precisam ser criadas no canal, e o vídeo relacionado e a playlist se marcam à mão no envio.

**Diferença com o estudo:** o estudo manda declarar "conteúdo alterado ou sintético" só para cena realista feita por IA. O lembrete do painel continua pedindo a declaração sempre, porque a narração usa voz clonada.

Testes: `tests/servidor/test_ficha_de_seo.py`.
