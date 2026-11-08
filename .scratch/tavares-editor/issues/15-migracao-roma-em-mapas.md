# 15: Migração do Roma em Mapas

**O que construir:** no perfil do Wedson, a ação "Trazer o Roma em Mapas" copia o Short 01 e as pautas 02 a 06 da pasta "Videos Dark Tavares" para o estúdio, no nicho "História e impérios em mapas", canal "01 - Roma em Mapas". A pasta de origem fica intacta.

**Bloqueado por:** 03.

**Status:** ready-for-agent

- [ ] A ação pede a pasta "Videos Dark Tavares" pela janela de pastas e copia o Short 01 (projeto, roteiro, descrição revisada, música e o MP4 renderizado, se estiver lá) para `01 - Roma em Mapas\videos\01 - Piratas`.
- [ ] O canal fica com o estilo 1, formato Vertical, canal modelo Map Extra e a voz IA (`7de80535`).
- [ ] As pautas 02 a 06 viram pautas aprovadas do canal.
- [ ] O `CONTEXTO.md` do canal recebe os resultados do Short 01 e a regra de capa de `referencia/canal2-roma-em-mapas/RESULTADOS.md` (o Short 01 foi publicado em 07/11: 528 visualizações, 6,2 h e +7 inscritos no primeiro dia). Esses números também entram na etapa 12 do Short 01.
- [ ] O Short 01 entra como vídeo pronto: etapas 6 a 10 concluídas e a etapa 11 com o pacote vindo do `descricao.txt` revisado. Já foi publicado: o Short 01 foi renderizado fora do painel e publicado em 07/11.
- [ ] Cada arquivo copiado é conferido por hash, e o relatório fica gravado na pasta do canal.
- [ ] A origem não muda: o teste confere o hash e a data de todos os arquivos antes e depois.
- [ ] O motor não é copiado (ele vive no painel, tarefa 01), e nada da Bíblia vai junto.
- [ ] Rodar de novo não duplica nada (o manifesto mostra que já foi trazido).
