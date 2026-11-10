# 47: O pacote com SEO de verdade, a capa e o título que chama

**O que construir:** pedidos do Wedson em 10/11: "arrumar o SEO do vídeo para ficar bem profissional, as palavras-chave, tudo certinho"; "criar uma capinha mais chamativa, e isso entra no SEO também"; "o nome [do canal] entra no SEO"; "o título e a foto são a embalagem, têm que ser chamativos; talvez colocar uma pergunta; pense nisso como publicidade e produtor de conteúdo sênior".

**Bloqueado por:** nada.

**Status:** done (10/11)

- [x] Antes do Claude do pacote, o painel pergunta ao autocompletar do YouTube (Brasil, português, sem chave e sem cota) o que as pessoas digitam sobre o assunto: as 2 primeiras palavras do título que importam e os nomes próprios dele. Com a chave do perfil e cota sobrando (com folga de 2.000 unidades para o Inspetor), entram também os títulos do tema com mais views no Brasil nos últimos 6 meses (101 unidades). Fica em `seo.json` e vai no pedido. Sem internet, o pacote sai assim mesmo, com o aviso.
- [x] O pedido do pacote foi reescrito como embalagem: título com gancho (pergunta, número ou contraste) e a busca principal no começo, até 60 caracteres no ideal; 2 títulos alternativos; descrição com a busca principal na primeira frase e o nome do canal; tags com as buscas reais e o nome do canal; de 3 a 6 palavras-chave; o comentário fixado com a pergunta do fim; e a capa (texto de 2 a 4 palavras, a palavra em amarelo e a cena). Tudo pelo humanizer.
- [x] A capa: no mapa, o motor desenha a cena escolhida sem a legenda (`--capa S03`, em `capa-base.png`) e o painel escreve o texto no alto, branco com contorno e a palavra de destaque em amarelo, sobre um escurecido suave (`capa.jpg`, 1080x1920). No meu material, a base é um quadro do vídeo final no instante escolhido. O documentário continua com a capa que o motor dele já faz. Se a capa falhar, fica o aviso e o pacote sai.
- [x] A aba Pacote mostra a capa, os títulos alternativos, as palavras-chave e o comentário fixado, cada um com o Copiar, e os lembretes de subir a capa e fixar o comentário. O pacote antigo (sem esses campos) abre igual.
