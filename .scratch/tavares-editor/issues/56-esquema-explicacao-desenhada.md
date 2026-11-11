# 56: O esquema (a explicação desenhada e animada)

**O que construir:** pedido do Wedson em 10/11, sobre o Short 17 ("Como Roma esvaziava o Coliseu em minutos?"): "senti falta de ilustrações animadas nas explicações; a partir do segundo 5 ele deveria fazer ilustrações da explicação, bonitinho, de como funcionava".

**O que a revisão achou:** o 17 já saiu com as correções da tarefa 55 (satélite e uma foto do Commons). Mas a explicação (S05 a S08: a porta, o ingresso, os corredores, a "máquina de fluxo") ficou em título, cartão de números, pergaminho com texto e uma foto, sobre o mapa da Itália inteira, onde o Coliseu de 190 m nem aparece. O motor só desenhava mecanismo de geografia (a lupa e o corte do terreno); não tinha como desenhar o funcionamento de uma obra ou de um sistema.

**Bloqueado por:** nada.

**Status:** done (10/11)

- [x] O elemento `esquema` no motor: um painel de papel (como o corte) com as partes que se desenham na palavra (elipse, caixa e polígono com o contorno traçado e a cor enchendo, linha com ponta ou tracejada, anel de marcas uma a uma, ícone e texto), o `pulsar` (destaque vermelho na palavra) e os `fluxos` (pontos que andam pelos caminhos, ou de dentro para fora com `radial`; com `uma_vez` o lugar esvazia).
- [x] A validação do painel conhece o esquema e diz o que falta em português; a referência da IA (PROJETO.md) ensina com o exemplo do Coliseu.
- [x] O pedido do quadro-chave e a skill da Fábrica: depois do gancho, cada passo da explicação aparece desenhado e animado (o mecanismo num esquema, o lugar numa lupa, o relevo num corte); o texto só dá nome ao desenho.
- [x] A conferência do desenho acusa a cena do meio (nem o gancho, nem o fecho) que passa dos 5 s só com texto sobre o mapa. O esquema pode atravessar os passos se cada cena acrescenta algo; a cena em que nada novo entra é apontada.
- [x] Testes: `tests/motores/test_motor_esquema.py`, `tests/servidor/test_esquema_no_projeto.py` e a trava de `test_regras_sem_conflito.py` (formas e materiais iguais no motor, no painel e na referência).
