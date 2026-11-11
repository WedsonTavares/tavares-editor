# 57: As palavras-chave do nicho no SEO (e o ruído da pesquisa)

**O que construir:** pedido do Wedson em 10/11: "no SEO, na descrição, tem que haver palavras-chave relacionadas ao tema, para eu ser encontrado; já tá legal lá, não quero que mude a estrutura, porém tem que adicionar palavras-chave do nicho, de uma forma mais ampla".

**O que a análise achou:** a pesquisa e o pedido do pacote olhavam só o assunto do vídeo (os nomes da pauta e do título). Nada levava as buscas amplas do nicho (Roma Antiga, Império Romano, história antiga). E a pesquisa tinha ruído: no Short 17 a primeira semente foi "cada" (palavra que começava uma linha da pauta), os "mais vistos do tema" vieram de música indiana e de banco, a régua brasileira (Maracanã) e as fontes (Phys.org, Dezeen) viravam sementes, e o Coliseu do título ia para o fim da fila.

**Bloqueado por:** nada.

**Status:** done (10/11)

- [x] A pesquisa busca também as palavras do canal e do nicho, cada uma sozinha ("roma", "historia", "imperios"), e grava em `seo.json` (`nicho`); a pesquisa feita antes desta tarefa ganha o nicho no pacote, sem buscar o resto de novo.
- [x] O pedido do pacote diz o nicho e mostra as buscas amplas (usar só as que combinam, nunca outro assunto nem o nome de outro canal). A estrutura da descrição continua a mesma: a frase do canal ("No Roma em Mapas, ...") leva de 3 a 5 buscas amplas do nicho, e as últimas tags também.
- [x] Nome próprio é o que aparece com maiúscula no meio de uma frase; a linha da régua, a das fontes e os endereços de site ficam de fora; o nome que também está no título vem na frente das sementes (e é ele que busca os mais vistos).
- [x] Testes em `tests/servidor/test_seo_do_nicho.py`.
