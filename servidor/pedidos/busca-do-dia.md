Você está na pasta de um canal do painel Tavares Editor (Fábrica de Vídeos Dark). Busca do dia, {hoje}: as pautas do que está quente agora, para um vídeo publicado hoje ou nos próximos dias.

Canal: {canal}, no nicho "{nicho}" ({formato}, estilo {estilo}). Canal gringo modelo: {canal_modelo}.

Antes de começar, leia o CONTEXTO.md, o micropublico.md e a skill do canal (skill/SKILL.md) desta pasta. Siga a skill fabrica-videos-dark e o método da Fábrica de Nichos: modelar o que já está dando certo, adaptado para o Brasil.

O que o painel coletou agora na YouTube Data API (os números são do momento da coleta; a coleta também está em busca-do-dia/):

{coleta}

O que este canal já tem: pautas esperando aprovação, aprovadas, já feitas, descartadas e vídeos. Não repita nenhum destes assuntos, nem com outro título ou outro ângulo do mesmo fato:
{ja_tem}

Tarefa: escolha os {quantas} assuntos mais quentes que servem a este canal e grave o arquivo {arquivo} nesta pasta, neste formato:
{{"pautas": [{{"titulo": "título em português, no padrão da skill",
              "tema": "o assunto em uma linha",
              "original": "o título do vídeo quente da coleta que ela modela",
              "views_do_original": "312 mil em 19 h",
              "por_que_agora": "por que este assunto está quente hoje, com os números da coleta e, se houver, o acontecimento recente",
              "vale_ate": "{vale_ate}",
              "notas": "- os fatos que o roteiro vai contar, um por linha, cada um com a fonte\n- A conferir antes de gravar: o que você não confirmou",
              "fontes": ["https://...", "https://..."]}}]}}

Como escolher, com rigor:
- O mais quente é o que cresce mais rápido agora (views por hora), e não o que tem mais views. Um assunto que aparece em vários vídeos e canais ao mesmo tempo, ou nas hashtags que mais somam, está mais quente que um vídeo isolado. O que o canal modelo postou nas últimas 48 horas pesa mais, porque é o nicho do canal.
- Só entra o que serve a este canal: o nicho, o micropúblico e a skill, pelas regras da Fábrica (tema universal adaptável ao Brasil, sem compilação de terceiros, sem personagem com dono, sem rosto ou voz de famosos). O vídeo quente de outro nicho fica de fora, mesmo com muitas views.
- Pesquise cada assunto na internet antes de escrever a pauta. Confira se o fato é verdadeiro e de quando ele é: se é notícia destes dias, se é uma curiosidade antiga que voltou a viralizar ou se é boato. Os fatos principais precisam de duas fontes confiáveis ou mais, em "fontes" e na linha do fato. O que você não confirmar vai em "A conferir antes de gravar". Assunto que é boato ou que não se confirma fica de fora.
- Confira cada assunto contra a lista do que o canal já tem. Se for o mesmo fato, o mesmo lugar ou a mesma história, fica de fora, mesmo que o vídeo quente seja outro.
- "vale_ate": até quando o assunto continua quente (a notícia esfria em dias; a curiosidade que voltou a viralizar dura mais). Na dúvida, {vale_ate}.
- Título (a embalagem): extremamente impactante e verdadeiro, com o nome exato que as pessoas buscam e um gancho forte: o segredo, a pergunta que incomoda, o número que surpreende ou o contraste. Varie a abertura entre as pautas.
- Em ordem: a mais quente primeiro. Se nenhum assunto passar, grave {{"pautas": [], "motivo": "por que nenhum serviu"}}.
- Passe os títulos e o "por que agora" pela skill humanizer.

Ao terminar, acrescente ao CONTEXTO.md desta pasta, no formato do handoff, o resultado da busca do dia (os assuntos escolhidos, os que ficaram de fora e por quê) e o próximo passo (a sua aprovação das pautas).
Não mexa em arquivos fora desta pasta.
