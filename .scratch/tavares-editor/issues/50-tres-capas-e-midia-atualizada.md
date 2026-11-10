# 50: Três capas para escolher, a capa que não carregava e o áudio refeito que não atualizava

**O que construir:** pedidos do Wedson em 10/11: "na aba Narração, quando eu refaço, não está atualizando o áudio; o vídeo final sai certo, mas eu preciso ouvir o áudio novo antes de aprovar"; "a capa do pacote não carregou, não consegui pegar a fotinha"; "quero que gere três capas alternativas para eu escolher, tudo voltado para SEO e chamativa".

**Bloqueado por:** nada.

**Status:** done (10/11)

- [x] Áudio refeito: o player da aba Narração usava sempre o mesmo endereço (`S02.wav`), e o navegador tocava a cópia guardada. Agora cada parte traz a versão do arquivo (a hora em que foi gravado), que vai no endereço e troca o player, e o áudio vai com `Cache-Control: no-store`.
- [x] Capa que não carregava: a imagem ia sem o token do painel (a imagem não manda cabeçalho), e o painel recusava. Agora vai pelo `urlDeMidia`, como os áudios e vídeos. A capa do vídeo 15 tinha sido gerada certa na pasta.
- [x] Capa mais forte: a base era o quadro de 0,8 s depois do começo da cena, e a do vídeo 15 saiu com o mapa vazio. Agora o motor pega o momento mais cheio da cena (o que já entrou e ainda não saiu, depois da viagem da câmera), sem a legenda e sem o título, a faixa e o botão de curtir do vídeo. O texto quebra em linhas equilibradas ("1.900 / ANOS / DE PÉ", e não "1.900 / ANOS DE / PÉ").
- [x] Três capas: o pacote pede três alternativas, cada uma com um gancho (o número ou o fato que surpreende, a pergunta curta, o conflito ou a consequência), uma cena diferente e a palavra-chave quando couber. Saem `capa-1.jpg` a `capa-3.jpg`; a primeira já vira o `capa.jpg`. Na aba Pacote, as três aparecem lado a lado, e "Usar esta" troca o `capa.jpg` (a escolha fica em `capas.json`). O pacote antigo, com uma capa só, continua valendo.
