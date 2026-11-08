# 07: Quadro-chave do mapa ilustrado

**O que construir:** com o roteiro aprovado num canal de estilo 1, o Claude transforma o roteiro no projeto de cenas do motor do mapa, o motor desenha três quadros, e você aprova o visual antes de gastar narração e render.

**Bloqueado por:** 01, 05.

**Status:** done

- [x] A etapa 7 entra na fila depois da aprovação do roteiro, e o Claude gera o projeto de cenas por um pedido versionado.
- [x] O projeto é validado contra um esquema do motor do mapa. Projeto inválido falha a etapa com o erro em português.
- [x] O motor desenha três quadros (início, meio e fim), que aparecem no Monitor.
- [x] A voz do canal é gravada no projeto.
- [x] Aprovar libera a narração. Reprovar com comentário refaz o projeto a partir do comentário e guarda a versão anterior.

## Comments

- 07/11/2026: conferida pela tela no Linux, com o **motor de verdade** e um `claude` de mentira que entrega as 4 primeiras cenas do Short 01. Os três quadros saíram no estilo do Short 01.
- `motores/mapa/PROJETO.md`: a referência do projeto para o Claude, com os 15 elementos (um exemplo real de cada, tirado do Short 01), os ícones, a área do mapa e a sintaxe de tempo. Vai inteira no pedido.
- O painel confere o projeto antes do render (`servidor/projeto_mapa.py`: cenas, ids, câmera dentro do mapa, tipos de elemento) e preenche a voz do canal e o nome do MP4.
- Aprovar uma etapa põe a seguinte na fila sozinha, quando ela já roda no painel.
- Refazer uma etapa tira da fila as seguintes que ainda não começaram, e recusa se uma delas estiver rodando.
- Os motores rodam num executor próprio (`servidor/motores.py`), que encerra o motor e o FFmpeg quando o painel fecha.
- O quadro-chave do documentário fica para a tarefa 14 e aparece como indisponível nos canais desse estilo.
- 07/11/2026, revisão (padrões e especificação), corrigido no mesmo dia:
  - o projeto agora é conferido contra o que o motor tem: ícones, camadas e navios que existem, cores `#RRGGBB`, posições em números e referências de tempo para cenas que existem. Antes, isso passava e quebrava ou travava o motor;
  - o motor que fica 15 min sem responder é encerrado, com aviso.
