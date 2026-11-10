Você está na pasta de uma pesquisa de nichos do painel Tavares Editor (Fábrica de Vídeos Dark). O painel já achou canais gringos novos que estão crescendo rápido, com números {conferencia}. Tema da pesquisa: {tema}.

Os canais (cada um com a idade em dias, as views por dia desde a criação, o vídeo mais visto e o "calor": quente com 10 mil views por dia ou um vídeo com 100 mil; aquecido com 2 mil por dia ou um vídeo com 20 mil):
{candidatos}

Tarefa: julgue cada canal pelas regras da Fábrica de Nichos, junte os aprovados em nichos e escreva o arquivo filtro.json nesta pasta, neste formato:
{{"canais": [{{"canal_id": "...", "aprovado": true, "motivo": "...", "nicho_sugerido": "...", "nome_brasileiro": "...", "angulo": "..."}}],
 "nichos": [{{"nome": "...", "temas": ["...", "..."], "canais": ["canal_id", "..."], "por_que": "...", "angulo": "..."}}]}}
- aprovado: true só se o tema é universal e dá para adaptar à cultura brasileira, sem compilação de vídeos de terceiros, sem personagem com dono (marca, desenho, filme) e sem rosto ou voz de famosos. Na dúvida, false, e diga o porquê. Jogo com personagens do próprio jogo (GTA, Minecraft) vale quando o vídeo é gravado por quem posta, sem clipe de outro criador.
- motivo: uma frase com o porquê, usando os títulos e os números acima.
- nicho_sugerido: o nicho em português, curto (ex.: "História e impérios em mapas").
- nome_brasileiro: um nome de canal em português para a versão brasileira, sem traduzir o nome do canal gringo ao pé da letra.
- angulo: como adaptar para o Brasil em uma frase (ex.: comparar distâncias com cidades brasileiras).
- nichos: junte os canais aprovados que falam do mesmo assunto num nicho só (vários canais novos no mesmo assunto é o sinal mais forte de nicho quente). Cada canal aprovado entra em um nicho; um canal sozinho também vira nicho.
  - nome: o nicho em português, curto e específico (ex.: "GTA 6: comparações e mudanças", não só "Jogos").
  - temas: de 2 a 6 temas ou formatos que estão dando certo nesse nicho, tirados dos títulos e dos números (ex.: "GTA 5 vs GTA 6 lado a lado", "o que o GTA 6 mudou", "enquete de 8 segundos").
  - por_que: uma frase com o porquê de o nicho estar quente agora (ex.: lançamento, data, assunto do momento), com os números.
  - angulo: como o Brasil entra nesse nicho, em uma frase.
- Julgue todos os canais da lista, quentes e aquecidos. Não invente números nem canais.
- Siga a skill fabrica-videos-dark e passe os textos pela skill humanizer.

Não mexa em arquivos fora desta pasta.
