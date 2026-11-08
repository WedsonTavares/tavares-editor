# 12: Mineração e filtro no nicho

**O que construir:** dentro do nicho, a mineração acha canais gringos novos pela API e pela busca interna do YouTube (yt-dlp), o filtro aplica as regras da Fábrica, e você escolhe um candidato e dá o nome brasileiro. Essa aprovação cria o canal numerado.

**Bloqueado por:** 05, 11.

**Status:** feito (08/11), com o pedido do Wedson de pesquisar também sem nicho (pesquisa geral). A conferência com a chave e o yt-dlp de verdade é no pcprincipal (tarefa 19).

- [x] A pesquisa recebe o tema (termos separados por vírgula; em branco, a pesquisa geral com termos em inglês, espanhol, alemão e francês) e a janela de dias (padrão de 21). Roda ao lado da fila, não dentro dela: não usa a placa de vídeo, e a fila do painel é só de vídeos.
- [x] Com chave: busca pela API e pelo yt-dlp, e confirma a data de criação, os inscritos e as views pela API, contando a cota.
- [x] Sem chave ou sem cota: segue só pelo yt-dlp, com pausa entre as chamadas, e a tela avisa.
- [x] A etapa 2 aplica as regras da Fábrica (canal com até 3 semanas, 3 ou mais vídeos com 100 mil views, tema universal adaptável, sem compilação de terceiros nem personagem com dono) e grava os candidatos, com números e motivo, na pasta de pesquisa do nicho.
- [x] Aprovação 1: escolher um candidato cria o nicho (novo ou um que já existe) e abre o formulário do canal com o nome sugerido, o canal modelo e o formato preenchidos; você escolhe o estilo e a voz. A etapa 3 chega com a tarefa 13.
- [x] A pesquisa fica guardada no nicho e pode gerar outros canais depois.
- [x] Mineração com mais de 7 dias aparece como "desatualizada", com o botão de minerar de novo. Os números vêm sempre do dia (ressalva do Wedson na Q36).

**Como ficou (08/11):**

- Pedido do Wedson: "Novo nicho" confuso. Agora a janela Nicho tem dois caminhos: escolher uma pasta que já existe (vira o nicho sem mudar nada dentro; só entram o nicho.json e o CONTEXTO.md se faltarem) ou criar um novo, com a pergunta "você já tem a referência?": sim (nome e pasta) ou "pesquise para mim" (tema opcional; em branco, pesquisa geral).
- A pesquisa: com a chave, a busca do Google pelos vídeos mais vistos publicados nos últimos 21 dias (Shorts e qualquer duração; 100 unidades cada) e, sempre, a busca do yt-dlp com o filtro "Shorts deste mês". A API confere a data de criação, os inscritos e as views de cada canal e conta os vídeos com 100 mil views (lista de envios e números: 2 unidades por canal). Candidatos: 3 ou mais sucessos; promissores: 1 ou 2. A estimativa de cota aparece antes (pesquisa geral: cerca de 1.660 unidades).
- O Claude julga os canais pelas regras da Fábrica e sugere o nicho, o nome brasileiro e o ângulo (`servidor/pedidos/filtro-de-nichos.md`), num processo do Claude só da pesquisa, no mesmo rodízio de contas. Se ele não puder, os números ficam e o aviso explica. Os aprovados vêm primeiro; os reprovados, no fim.
- Tudo fica em `<estúdio>/_pesquisas/<data> - <tema>/`: pedido.json, candidatos.json, filtro.json, resultado.json e relatorio.md. A lista "Pesquisas de nichos" (ícone de relógio no Estúdio) reabre e marca as vencidas (7 dias), com "Pesquisar de novo".
- O yt-dlp deste Linux é de 2024 e já não lê a busca do YouTube; o formato da saída foi tratado com tolerância (campo faltando não quebra) e a conferência de verdade é no pcprincipal, que tem o yt-dlp novo do winget.
- Revisão em dois eixos, corrigida (08/11): a cota que acaba no meio (no painel ou no Google) faz a pesquisa seguir pelo yt-dlp com o que já achou, em vez de falhar; duas pesquisas no mesmo minuto ganham pastas separadas, criadas pelo módulo Estúdio; fechar o painel para a pesquisa no próximo passo e para o yt-dlp e o Claude dela; a janela de dias e os idiomas (inglês, espanhol, alemão e francês) valem na busca e no relatório; sem a chave, o pedido ao Claude avisa que a data de criação não foi conferida; promissor (1 ou 2 sucessos) e pesquisa vencida não viram canal modelo; o Claude da pesquisa pode usar as skills.
- Pesquisa dentro de um nicho que já existe (lupa na linha do nicho, no Estúdio): fica na pasta `pesquisas` do nicho, e o candidato escolhido vai para esse nicho.
- "Pasta que já existe" não aceita a raiz do estúdio, a pasta de um nicho ou canal do painel (nem dentro delas) nem coisa de outro perfil.
- Ainda pendente: conferir se o título traduzido já existe no YouTube Brasil (etapa 2 do método). O Claude da pesquisa não busca na internet; dá para fazer depois do filtro, buscando o nome sugerido pela API (100 unidades por canal).
