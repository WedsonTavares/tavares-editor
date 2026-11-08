# 15: Migração do Roma em Mapas

**O que construir:** no perfil do Wedson, a ação "Trazer o Roma em Mapas" copia o Short 01 e as pautas 02 a 06 da pasta "Videos Dark Tavares" para o estúdio, no nicho "História e impérios em mapas", canal "01 - Roma em Mapas". A pasta de origem fica intacta.

**Bloqueado por:** 03.

**Status:** feito (08/11). A primeira vez de verdade é no pcprincipal, na tarefa 19.

- [x] A ação pede a pasta "Videos Dark Tavares" pela janela de pastas e copia o Short 01 (projeto, roteiro, descrição revisada, música e o MP4 renderizado, se estiver lá) para `01 - Roma em Mapas\videos\01 - Piratas`.
- [x] O canal fica com o estilo 1, formato Vertical, canal modelo Map Extra e a voz IA (`7de80535`).
- [x] As pautas 02 a 06 viram pautas aprovadas do canal.
- [x] O `CONTEXTO.md` do canal recebe os resultados do Short 01 e a regra de capa de `referencia/canal2-roma-em-mapas/RESULTADOS.md` (o Short 01 foi publicado em 07/11: 528 visualizações, 6,2 h e +7 inscritos no primeiro dia). Esses números também entram na etapa 12 do Short 01.
- [x] O Short 01 entra como vídeo pronto: etapas 6 a 10 concluídas e a etapa 11 com o pacote vindo do `descricao.txt` revisado. Já foi publicado: o Short 01 foi renderizado fora do painel e publicado em 07/11.
- [x] Cada arquivo copiado é conferido por hash, e o relatório fica gravado na pasta do canal.
- [x] A origem não muda: o teste confere o hash e a data de todos os arquivos antes e depois.
- [x] O motor não é copiado (ele vive no painel, tarefa 01), e nada da Bíblia vai junto.
- [x] Rodar de novo não duplica nada (o manifesto mostra que já foi trazido).

**Como ficou:**

- No Estúdio, o cartão "Trazer o Roma em Mapas" (some depois de usado) abre a janela de pastas na `Videos Dark Tavares` da Área de Trabalho. Serve também escolher a própria pasta `Canal 2 - Roma em Mapas`.
- Do Short vêm `projeto.json`, `roteiro.md`, `legendas.srt`, `musica/`, `audio/` e o MP4 (na pasta do Short ou, se você o moveu, na do canal ou na principal). A narração ganha o `.meta.json`, para um ajuste futuro não narrar de novo o que já está certo.
- A descrição publicada é a revisada no painel (`referencia/canal2-roma-em-mapas`); se a da origem for outra, ela fica ao lado, como `descricao-origem.txt`. O `pacote.json` sai dela.
- As métricas do primeiro dia ficam em `metricas.json` do vídeo, para a etapa 12 (tarefa 11) ler.
- O canal recebe `PAUTAS.md`, `pautas.json` (02 a 06, aprovadas: o formato que a tarefa 13 lê), `CREDITOS.md`, `RESULTADOS.md` e a música do Short na pasta `musica`, para o Short 02 já sair com ela. O `CONTEXTO.md` do canal ganha as seções "Resultados e aprendizados" e "Pautas aprovadas", sem as notas de desenvolvimento.
- Achado no caminho: o `projeto.json` real do Short 01 não passava na validação do painel. Corrigido para seguir o motor: cena sem `camera` continua a anterior (só a primeira precisa ter), zoom de 0,95 a 8 e seta com ponto da tela `{x, y}`.
- Só no perfil do Wedson (nome começando por "Wedson"), como diz a decisão Q27: o perfil da esposa começa vazio, e o cartão não aparece para ela.
- Um nicho "História e impérios em mapas" já criado é reaproveitado (é só um nome). Um canal "Roma em Mapas" feito à mão não é: a migração para e explica, para não misturar estilo, formato e voz diferentes.
- Tudo ou nada: se um arquivo não puder ser lido (aberto em outro programa, por exemplo), as pastas criadas na tentativa saem e o banco volta atrás. Dá para tentar de novo.
- O MP4 trazido é o do nome do projeto (`Short01_Piratas.mp4`), nunca o primeiro `.mp4` da pasta. Um `arquivo_saida` estranho na origem não leva o vídeo para fora da pasta.
- O projeto passa pela mesma validação do painel e mantém a voz do Short 01 (com o `num_step` 32), para um ajuste futuro narrar igual.
- As etapas mudam pela máquina de estados (a tela recebe o aviso), e a criação das pastas fica no módulo Estúdio.
- O que ainda não é lido por nenhuma etapa: `metricas.json` (tarefa 11) e `pautas.json` (tarefa 13). As duas tarefas têm uma nota sobre isso.
