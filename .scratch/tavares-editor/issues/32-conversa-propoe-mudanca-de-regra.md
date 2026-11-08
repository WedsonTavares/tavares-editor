# 32: A Conversa propõe uma mudança de regra

**O que construir:** relato do Wedson em 08/11: "precisava adicionar uma regrinha … e não consegui via chat por conta das regras". A Conversa só lê, por decisão da tarefa 26: ela não grava arquivo. Para mudar como o Claude trabalha, o Wedson hoje precisa editar arquivos. Com esta tarefa, a Conversa escreve a proposta da regra e ela só entra com a aprovação dele.

**Bloqueado por:** 26.

**Status:** ready-for-agent

- [ ] Na Conversa do canal ou do vídeo, um pedido como "toda vez faça X" vira uma proposta de regra:
    - o que muda;
    - onde entra: a skill do canal ou uma regra geral da Fábrica;
    - o texto exato.
- [ ] A proposta aparece com "Aprovar" e "Descartar". Aprovada, entra na skill do canal (versão nova, pelo `skill_do_canal`) ou na seção de regras do Wedson da skill `fabrica-videos-dark`, e fica no `CONTEXTO.md`.
- [ ] O Claude da Conversa continua sem escrever arquivo: quem grava é o painel, depois do sim.
