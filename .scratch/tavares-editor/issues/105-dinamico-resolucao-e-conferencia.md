# 105: a resolução e os quadros por segundo do Material dinâmico

**O que construir:** no estilo Material dinâmico, o painel põe no roteiro de edição a qualidade de saída, pelo bruto que veio. O Claude não escolhe.

Pedido do Wedson (14/11): "4K 60 quadros, ou 1440p 60 quadros, dependendo do bruto que vier, e o shorts 1080p".

**Bloqueado por:** 102, 104.

**Status:** done (14/11)

- [x] **O Short:** sai em 1080x1920.
- [x] **O vídeo longo:** sai em 2160 se a maior gravação do roteiro tem 2160 linhas ou mais, em 1440 se tem 1440 ou mais, e em 1080 nos outros casos.
- [x] **Os quadros por segundo:** 60 se a gravação principal do roteiro tem 50 qps ou mais, e 30 nos outros casos.
- [x] O painel grava os dois no roteiro na 7M, na 8M e no ajuste, como já faz com o nome do MP4.
- [x] A conferência do vídeo final confere a resolução e os qps do roteiro. Os outros vídeos são conferidos como hoje: 1080p a 30 no meu material, e os do mapa pelo projeto.
- [x] A prévia rápida continua leve (a metade da resolução).

**Como ficou (14/11):** a 6M mede os quadros por segundo de cada gravação. `roteiro_de_edicao.qualidade_pelo_bruto` decide, e `gravar_qualidade` grava na 7M, na 8M e na montagem. A conferência recebe o tamanho só quando o vídeo longo sai acima de 1080p.
