# 55: Cada vídeo começa do zero (e o Short 16 que saiu no formato antigo)

**O que construir:** pedido do Wedson em 10/11: "o último vídeo que saiu não saiu atualizado" (o Short 16, "Por que o concreto de Roma se consertava sozinho?", saiu no pergaminho, sem foto) e "a cada vídeo novo a IA fica pegando o contexto ou é contexto iniciado do zero? Se for iniciar do zero, beleza, mas se for pegar contexto antigo de outros vídeos, não".

**O que a análise achou:**

- O painel estava na versão nova (atualizado às 22:00, servidor religado às 22:00:55, vídeo começado às 22:01). O pergaminho veio do canal: o visual satélite da tarefa 53 vale por canal, e o Roma em Mapas estava sem ele marcado.
- A IA do quadro-chave não pôs foto: "não consegui confirmar o nome do arquivo nem a licença". O pedido dizia "até 3", e um nome errado derrubava a etapa inteira, em vez de voltar para ela corrigir.
- Cada etapa abre uma sessão nova do Claude, e a memória dele é separada por pasta de vídeo. Mas o pedido de toda etapa de vídeo levava o diário do canal (o CONTEXTO.md dele, 15 KB desde 08/11, com conversas e anotações velhas: like depois da virada, 150 a 315 palavras, títulos "Como Roma...", capa "no estilo mapa ilustrado, 2 ou 3 palavras") e o pedido do roteiro levava o roteiro aprovado de outro vídeo.

**Bloqueado por:** nada.

**Status:** done (10/11)

- [x] O Roma em Mapas passou para o visual satélite (no banco, como a aba Áreas faz; volta por lá).
- [x] As etapas de um vídeo levam do canal só a skill do canal e as regras aprovadas na Conversa, com o aviso de que o vídeo começa do zero. O diário do canal fica para as etapas do canal e para a etapa 12 (que propõe a skill nova e é avisada de que anotação velha não volta). O roteiro de outro vídeo saiu do pedido do roteiro; a lista de títulos recentes ficou, porque só diz o que não repetir.
- [x] O quadro-chave pede de 1 a 3 fotos e diz que o painel confere o nome e a licença. O projeto que o painel recusa (foto que não existe, licença que não serve, elemento errado) volta para a IA na mesma sessão, com o motivo e os nomes parecidos, até 2 vezes; só então a etapa falha.
- [x] Testes em `tests/servidor/test_cada_video_do_zero.py`; o teste antigo que exigia o diário do canal no pedido mudou junto com a decisão Q35 em `docs/decisoes.md`.
