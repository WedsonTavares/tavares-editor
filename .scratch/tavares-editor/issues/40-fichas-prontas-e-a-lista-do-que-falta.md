# 40: Fichas prontas no canal e a lista do que falta

**O que construir:** pedido do Wedson em 09/11, no nicho de jogos. O Claude (Cowork) entregou 20 fichas de Shorts de GTA em pastas (`GTA/Vídeos (ranking)/NN - .../pauta.md` e `material/`), e o painel não mostrou nada: o Wedson teve de copiar pasta, mover skill e descobrir sozinho o que faltava. "Por que isso não aconteceu de forma automática e não foi ilustrativo? Poderia ter colocado informação dentro do editor para a gente entender: onde pegar, o que fazer e por quê." E: "não era para fazer parecido com o de Roma, criar?". Regra dele: "não pode interferir em nada do que já funciona; a melhoria é só complemento".

(O número 39 ficou para o mapa plano do mundo inteiro, citado na tarefa 38.)

**Bloqueado por:** nada.

**Status:** done (09/11)

- [x] **Fichas no canal, como as pautas do Roma.** O painel acha sozinho as fichas na pasta do nicho (pasta com `pauta.md` que não é pasta de vídeo) e mostra no canal, em "Fichas para fazer", com o título, o formato, quando dá para fazer e o que ela pede. O botão "Criar" faz o vídeo pelo jeito "com o meu material", traz o `pauta.md` e o material da ficha (sem copiar gravação grande: link no mesmo disco) e abre a aba Material. A ficha que já virou vídeo some da lista; volta se o vídeo for apagado.
- [x] **A lista do que falta, na aba Material.** O painel lê as tabelas da ficha (texto na tela, o que gravar) e o "salve como `material/...`" da narração, e mostra cada arquivo com ✓ ou ✗, o que é, onde pegar (a Biblioteca de áudio do YouTube para música, o VoiceStudio para narração, o jogo para gravação) e em que campo soltar. Com tudo ✓, diz para rodar a 6M. O que você gravou na ficha depois de criar o vídeo vem com "Trazer da ficha".
- [x] **Skill pronta pela tela.** Canal sem skill e com uma skill pronta na pasta do nicho (`.../skill/SKILL.md`): o aviso oferece "Usar esta skill", e o painel copia para o canal. Nada de copiar pasta à mão.
- [x] **O próximo passo do vídeo no Monitor.** Uma linha no topo do vídeo com o que fazer agora (a etapa em que ele está, ou o que falta da ficha).
- [x] Nada do que já existe muda: pautas, "Criar e começar", "Com um título", "Com o meu material" e o vídeo sem ficha continuam iguais.

**Como ficou:** `servidor/fichas.py` (achar, ler as tabelas, trazer por link, a origem do vídeo pela marca `ficha.json` ou pelo mesmo pauta.md, skill pronta), as rotas `GET /canais/{id}/fichas`, `GET /canais/{id}/skills-prontas`, `POST /canais/{id}/skill/usar`, `GET /videos/{id}/ficha` e `POST /videos/{id}/ficha/trazer`, e `"ficha"` no vídeo novo. Na tela: "Fichas para fazer" depois da skill do canal, "Usar esta skill" no lugar do aviso, "O que a ficha pede" no topo da aba Material e a linha do próximo passo no topo do vídeo. Testes em `tests/servidor/test_fichas.py`; conferido numa cópia do painel com as 20 fichas reais (folha a folha no Edge sem janela).
