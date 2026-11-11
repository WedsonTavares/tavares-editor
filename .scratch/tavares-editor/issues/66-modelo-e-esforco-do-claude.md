# 66: o modelo e o esforço do Claude

**O que construir:** pedido do Wedson em 11/11: "use sempre o Opus 5.5, e X-High nas etapas que decidem a qualidade, e médio nas simples. Precisa ter um registro para ele não ficar perdendo qualidade." O teto que ele deu é o Opus 5.5 em xhigh.

O painel chamava o `claude -p` sem modelo nem esforço. As cinco contas têm cada uma a pasta própria (CLAUDE_CONFIG_DIR), sem modelo nem esforço definidos, então cada uma usava o padrão dela. O `model: opus` do Claude Code do PC não vale para elas. Nas 15 conversas do dia 11/11, 493 respostas vieram do Opus 5.5 e 28 do Sonnet 5.5 (uma etapa inteira), todas com esforço medium.

**Status:** done (11/11)

- [x] `servidor/claude.py`: `MODELO = "claude-opus-5-5"`; toda chamada leva `--model` e `--effort` (`comando`), sem `--fallback-model`. O executor lê o modelo que respondeu no stream-json (`ResultadoClaude.modelo`).
- [x] `servidor/etapas.py`: `esforco_da_etapa` dá xhigh no micropúblico, formato, pautas, roteiro, quadro-chave, decupagem, ajustes e métricas, e medium no resto. A etapa marca o esforço quando começa (`ESFORCO_DA_ETAPA`), e ele vale para todo Claude dela, inclusive as revisões. A Conversa e a pesquisa de nichos ficam no medium.
- [x] O registro: o log diz "Usando a conta X do Claude (Opus 5.5, esforço xhigh)." e, se outro modelo responder, "Atenção: quem respondeu foi o ..., não o Opus 5.5 pedido."
- [x] A decisão está em `docs/decisoes.md` (Ferramentas de cada etapa). Testes: `tests/servidor/test_modelo_e_esforco.py`.
