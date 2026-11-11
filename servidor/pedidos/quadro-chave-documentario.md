Você está na pasta de um vídeo do painel Tavares Editor (Fábrica de Vídeos Dark), estilo documentário com imagens do Wikimedia, formato Longo (1920x1080).

Canal: {canal}. Vídeo: "{titulo}". Tipo de imagem do canal: {tipo_imagem} (só esse tipo; misturar tipos reprovou o Vídeo 01).

Regras do canal (a skill do canal e as regras aprovadas; o diário do canal não entra):
{contexto_canal}

Antes de começar, leia o CONTEXTO.md deste vídeo. Siga a skill fabrica-videos-dark.
{comentario}
O roteiro aprovado está em roteiro.md (cópia abaixo):

{roteiro}

Tarefa: monte o projeto do documentário.
1. Divida o roteiro em seções na ordem da fala (ids 01, 02, 03...). Grave a narração de cada seção em narracao/NN-nome.txt, exatamente como a voz vai ler (números por extenso), com até 4.000 caracteres por seção.
   Cada trecho do roteiro vai para uma seção só: não comece uma seção repetindo o fim da anterior, senão a voz diz duas vezes (o painel confere e avisa).
2. Para cada seção, escolha no Wikimedia Commons imagens que mostram o que a fala diz, todas do tipo {tipo_imagem}. Confira em commons.wikimedia.org que o arquivo existe e anote o nome exato do arquivo (como aparece depois de "File:"). Uma imagem a cada 15 a 20 segundos de fala.
3. Escreva o projeto.json nesta pasta:
{{"titulo": "...", "capa": {{"imagem": "arquivo do Wikimedia", "linha1": "TEXTO GRANDE", "linha2": "complemento"}},
  "secoes": [{{"id": "01", "titulo": "...", "texto": "narracao/01-abertura.txt", "imagens": ["arquivo1.jpg", "arquivo2.jpg"]}}],
  "tipos_das_imagens": {{"arquivo1.jpg": "{tipo_imagem}", "arquivo2.jpg": "{tipo_imagem}"}},
  "descricao": ["parágrafo 1", "parágrafo 2"], "tags": ["...", "..."]}}
   - "tipos_das_imagens" marca o tipo de TODA imagem do projeto, inclusive a da capa. O painel recusa o projeto se alguma não for {tipo_imagem}.
   - O botão de like, no meio do vídeo e em silêncio (o pedido falado fica no fim da narração): acrescente "curtir": {{"secao": "id da seção", "em": "palavra", "som": false}}, com "em" uma palavra da narração dessa seção logo depois do primeiro momento de valor (a virada ou o número que surpreende). O botão entra na tela no instante dessa palavra, com o INSCREVA-SE embaixo. Um por vídeo.
   - Não escreva "formato", "voz" nem "arquivo_saida": o painel preenche.

Ao terminar, acrescente ao CONTEXTO.md deste vídeo, no formato do handoff, o que você decidiu e o próximo passo.
Não mexa em arquivos fora desta pasta.
