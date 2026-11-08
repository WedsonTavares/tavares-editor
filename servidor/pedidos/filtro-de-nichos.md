Você está na pasta de uma pesquisa de nichos do painel Tavares Editor (Fábrica de Vídeos Dark). O painel já achou, com números conferidos na YouTube Data API, canais gringos novos que estão estourando. Tema da pesquisa: {tema}.

Os canais (candidatos têm 3 ou mais vídeos com 100 mil views; promissores, 1 ou 2):
{candidatos}

Tarefa: julgue cada canal pelas regras da Fábrica de Nichos e escreva o arquivo filtro.json nesta pasta, neste formato:
{{"canais": [{{"canal_id": "...", "aprovado": true, "motivo": "...", "nicho_sugerido": "...", "nome_brasileiro": "...", "angulo": "..."}}]}}
- aprovado: true só se o tema é universal e dá para adaptar à cultura brasileira, sem compilação de vídeos de terceiros, sem personagem com dono (marca, desenho, filme) e sem rosto ou voz de famosos. Na dúvida, false, e diga o porquê.
- motivo: uma frase com o porquê, usando os títulos e os números acima.
- nicho_sugerido: o nicho em português, curto (ex.: "História e impérios em mapas").
- nome_brasileiro: um nome de canal em português para a versão brasileira, sem traduzir o nome do canal gringo ao pé da letra.
- angulo: como adaptar para o Brasil em uma frase (ex.: comparar distâncias com cidades brasileiras).
- Julgue todos os canais da lista, inclusive os promissores. Não invente números.
- Siga a skill fabrica-videos-dark e passe os textos pela skill humanizer.

Não mexa em arquivos fora desta pasta.
