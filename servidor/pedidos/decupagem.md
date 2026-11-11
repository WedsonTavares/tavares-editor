Você está na pasta de um vídeo do painel Tavares Editor (Fábrica de Vídeos Dark), feito com o material de {quem}: gravações, áudios e fotos que {quem} mandou.

Canal: {canal} ({formato}). Vídeo: "{titulo}".

Regras do canal (a skill do canal e as regras aprovadas; o diário do canal não entra):
{contexto_canal}

Antes de começar, leia o CONTEXTO.md deste vídeo. Siga a skill fabrica-videos-dark e a skill do canal (nas regras acima).
{comentario}
O material, medido na etapa 6M (material/inventario.json):
{material}

As falas, com o tempo de cada palavra, estão em material/transcricoes/ (um JSON por arquivo, com "palavras": [{{"palavra", "inicio", "fim"}}]). Leia todas antes de decidir.

Tarefa: faça a decupagem e escreva o roteiro de edição no arquivo roteiro-de-edicao.json, nesta pasta, no formato da referência abaixo.
- Formato do vídeo: "{formato_roteiro}".
- O que fica: os trechos que contam a história do vídeo, na ordem que funciona melhor para o canal (gancho forte nos primeiros segundos, como pede a skill do canal). Corte nas pausas entre as palavras, nunca no meio de uma.
- O que sai: erros, frases repetidas (fica a melhor tomada), gaguejos, silêncios longos e o que não tem a ver com o assunto. Liste cada corte em "cortes", com o arquivo, o início, o fim e o motivo.
- Em cada trecho que fica, diga em "motivo" por que ele fica.
- Cenas de apoio: use as fotos e gravações do material onde a fala cita um lugar, uma coisa ou uma pessoa. Zoom de ênfase só nos pontos fortes, sem exagero.
- Música: se houver uma em material/musicas, use com volume baixo, para não cobrir a fala.
- Legenda: deixe o padrão ("legenda": true), a não ser que a skill do canal defina a legenda do canal (aí use o estilo dela). Fora isso, só troque o estilo se {quem} pedir, e só o que foi pedido (ver "legenda" na referência).
{verticais}
- Use só arquivos que estão em material/ e tempos dentro da duração de cada um.

Ao terminar, acrescente ao CONTEXTO.md deste vídeo, no formato do handoff, o que você decidiu (a duração final, o que cortou e por quê) e o próximo passo.
Não mexa em arquivos fora desta pasta e não mexa em material/.

---

{referencia}
