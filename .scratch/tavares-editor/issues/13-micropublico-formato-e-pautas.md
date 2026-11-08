# 13: Micropúblico, formato e pautas

**O que construir:** com o canal criado, o Claude estuda o micropúblico e disseca o formato do canal modelo (a partir das legendas dos vídeos dele) e entrega 15 pautas. O grilling conduz as decisões pelo formulário de perguntas. Você aprova as pautas, e cada pauta aprovada vira um vídeo com um clique.

**Bloqueado por:** 12.

**Status:** done (08/11), menos as 3 versões de gancho

- [x] Ao criar o canal, as etapas 3 e 4 entram na fila sozinhas (a janela traz "Estudar o canal modelo agora" marcado). A 4 baixa pelo yt-dlp as legendas automáticas dos vídeos do canal modelo.
- [x] As perguntas do grilling chegam pelo formulário da tarefa 05, dentro da Conversa do canal (tarefa 29).
- [x] A etapa 4 grava a skill do canal (estrutura de roteiro, ganchos, ritmo e DNA visual), com versão e data de cada regra.
- [x] Antes de cada lote de pautas, a etapa 5 confere o canal modelo (os vídeos mais recentes) e os Shorts do nicho desta semana com mais views (busca do YouTube pelo yt-dlp). Os números do dia pela API, com a chave do YouTube, ficam para depois.
- [ ] Opção "3 versões com ganchos diferentes" ao criar o vídeo de uma pauta.
- [x] A etapa 5 grava 15 pautas, e a aprovação 2 escolhe quais viram vídeo.
- [x] "Criar vídeo desta pauta" cria a pasta numerada do vídeo, com a pauta como entrada do roteiro.
- [x] Os pedidos são versionados e citam a skill fabrica-videos-dark e o método da Fábrica de Nichos.

**Nota (tarefa 15):** o Roma em Mapas já chega com `pautas.json` na pasta do canal: lista de `{numero, titulo, original, views_do_original, tema, notas, aprovada}`. As pautas desta tarefa devem usar o mesmo arquivo.

**Nota (revisão da tarefa 11):** a regra do frescor da Q36, "regra da skill do canal com mais de 30 dias sem vídeo validado vai para revisão" (spec, módulo 20), ainda não está em nenhuma tarefa. A base já existe: `skill/historico.json` grava a data de cada versão e `publicacao.json` a data de cada decisão. Fazer junto com a etapa 4 desta tarefa, que escreve a primeira versão da skill.

**Como ficou:** as etapas 3 a 5 rodam no canal pela mesma fila e máquina de etapas dos vídeos (`Etapas._alvo`). A 4 baixa pelo yt-dlp a legenda dos 6 vídeos mais vistos do canal modelo (`modelo/`, com o índice por views) e instala a skill como versão nova (`skill_do_canal.instalar`). A 5 confere os vídeos mais recentes do modelo (`modelo/recentes.md`; os números do dia vêm do yt-dlp, a API fica para quando houver chave) e grava `pautas-novas.json`, que o painel numera depois da última pauta e do último vídeo e junta ao `pautas.json` com `"aprovada": null`; um lote novo substitui as pendentes do anterior. A aprovação 2 é pauta por pauta, no Monitor do canal ("Aprovar"/"Descartar"); só a aprovada tem "Criar e começar". A regra dos 30 dias (Q36) aparece como aviso na skill do canal. O canal ganhou a aba Etapas no Inspetor, e a Conversa do canal pede correção nas etapas dele.

**Fica para depois (tarefa nova):** "3 versões com ganchos diferentes" pede montar o vídeo três vezes com aberturas trocadas; é outra frente (montagem e pacote), não cabe no roteiro.

**Revisão em dois eixos, corrigida:** "Gerar 15 pautas novas" funciona depois do primeiro lote (refaz a etapa 5); a pauta descartada não volta no lote seguinte; um pautas.json quebrado não é regravado (a etapa para e avisa); voltando de perguntas ou do limite, as etapas 4 e 5 não apagam o que o Claude já fez; com etapa do canal rodando, a nota da Conversa espera; a Conversa do canal recarrega com as etapas do canal (as perguntas aparecem); na Fila, a falha sai quando a etapa sai do erro e não volta quando o bloco mais novo é tirado, e o limite subiu para 400 etapas (vídeo antigo aparece). Parcial, anotado: a versão e a data são da skill inteira, não de cada regra.
