# 12: Mineração e filtro no nicho

**O que construir:** dentro do nicho, a mineração acha canais gringos novos pela API e pela busca interna do YouTube (yt-dlp), o filtro aplica as regras da Fábrica, e você escolhe um candidato e dá o nome brasileiro. Essa aprovação cria o canal numerado.

**Bloqueado por:** 05, 11.

**Status:** ready-for-agent

- [ ] A etapa 1 recebe termos, idiomas, regiões e a janela de dias (padrão de 21) e entra na fila.
- [ ] Com chave: busca pela API e pelo yt-dlp, e confirma a data de criação, os inscritos e as views pela API, contando a cota.
- [ ] Sem chave ou sem cota: segue só pelo yt-dlp, com pausa entre as chamadas, e a tela avisa.
- [ ] A etapa 2 aplica as regras da Fábrica (canal com até 3 semanas, 3 ou mais vídeos com 100 mil views, tema universal adaptável, sem compilação de terceiros nem personagem com dono) e grava os candidatos, com números e motivo, na pasta de pesquisa do nicho.
- [ ] Aprovação 1: escolher um candidato e dar o nome cria o canal numerado com o canal modelo, já na etapa 3.
- [ ] A pesquisa fica guardada no nicho e pode gerar outros canais depois.
- [ ] Mineração com mais de 7 dias aparece como "desatualizada", com o botão de minerar de novo. Os números vêm sempre do dia (ressalva do Wedson na Q36).
