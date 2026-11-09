# 23: Quadro-chave e montagem do meu material

**O que construir:** Com a decupagem aprovada, o motor de edição desenha o quadro-chave no estilo do canal, você aprova, e a montagem final roda na fila, com anti-suspensão e retomada. Depois disso, o vídeo segue para ajustes, vídeo final, pacote e métricas, como no outro jeito.

**Bloqueado por:** 21, 22, 08.

**Status:** ready-for-human (feita no Linux em 08/11; falta a conferência no pcprincipal, na lista da tarefa 19)

- [x] A etapa 8M gera os quadros pelo motor de edição e espera aprovação.
- [x] A etapa 9M monta na fila em 1080p com NVENC, com progresso ao vivo e a timeline do Premiere ao lado do MP4.
- [x] Um item interrompido continua de onde parou.
- [x] Depois da 9M, o vídeo entra nas etapas 10 a 12 sem diferença do jeito "pauta".
- [ ] Conferência manual no pcprincipal com uma gravação de verdade do Wedson.

## Comments

- 08/11/2026, feita no Linux:
  - o painel conhece o motor de edição (`servidor/motores.py`, "edicao");
  - a 8M (`_executar_quadro_chave_material`) confere o roteiro, põe o nome do MP4 do painel (`01_Titulo.mp4`, como no outro jeito) e desenha os quadros de 10%, 50% e 90%; espera a aprovação;
  - a 9M (`_montar_material`) guarda o vídeo anterior em `versoes/`, faz a prévia rápida (evento `previa`, a tela mostra) e o vídeo final em 1080p, com a timeline do Premiere ao lado. A fila mantém o PC acordado; interrompida, continua de onde parou (o motor aproveita os trechos de `_montagem/edicao/`);
  - as etapas 10 a 12 tratam o vídeo de material: o vídeo final e a duração esperada vêm do roteiro de edição (`roteiro_de_edicao.video_final`), no player, na conferência e no Aprovar da etapa 10; o ajuste (`ajustes-material.md`) edita só o que foi pedido no roteiro de edição, com o anterior em `versoes/` (e de volta, se o Claude estragar), e o motor remonta só o que mudou; o pacote recebe a fala de cada trecho, com o tempo (`fala_em_ordem`), no lugar do `roteiro.md`;
  - conferido pela tela com o motor de verdade: envio, 6M, 7M, 8M com os três quadros (legenda em Montserrat Black), 9M e a conferência da etapa 10 (1080x1920, 30 qps, 4,5 s, -13,5 LUFS, sincronia boa; aqui a codificação caiu para a CPU, como esperado no Linux).
- 08/11/2026, revisão (padrões e spec), corrigida no mesmo dia:
  - a barra da Fila mostra o andamento da 9M (o motor de edição conta em "trechos", e o painel só passava "quadros" e "cenas");
  - a 8M reprovada com pedido muda no roteiro de edição só o que foi pedido e redesenha; o ajuste também (o mesmo `ajustes-material.md`), refaz a prévia, sobe a versão e confere se o MP4 apareceu;
  - a 9M interrompida depois da prévia continua pelo final, sem refazer a prévia nem criar uma pasta de versão a mais;
  - voltando de perguntas ou do limite no meio de uma correção, vale a cópia do roteiro guardada antes; a parada para assistir guarda a sessão do ajuste;
  - roteiro editado à mão e quebrado: o player e o Aprovar explicam, sem erro 500; o "é material?" vem do jeito do vídeo;
  - a conferência diz "o esperado", e não "a narração pede"; o pacote do Longo faz os capítulos pelos tempos da fala (com hora, acima de 60 min); a etapa 12 sabe do roteiro de edição; a legenda segue a da skill do canal, quando ela definir;
  - a lista de saídas, o nome do MP4 e o vídeo final (`VideoFinal`) ficam num lugar só.
- Falta: a conferência no pcprincipal com uma gravação de verdade do Wedson (na lista da tarefa 19).
