# 32: A Conversa propõe uma mudança de regra

**O que construir:** relato do Wedson em 08/11: "precisava adicionar uma regrinha … e não consegui via chat por conta das regras". A Conversa só lê, por decisão da tarefa 26: ela não grava arquivo. Para mudar como o Claude trabalha, o Wedson hoje precisa editar arquivos. Com esta tarefa, a Conversa escreve a proposta da regra e ela só entra com a aprovação dele.

**Bloqueado por:** 26.

**Status:** done

- [x] Na Conversa do canal ou do vídeo, um pedido como "toda vez faça X" vira uma proposta de regra:
    - o que muda;
    - onde entra: a skill do canal ou uma regra geral da Fábrica;
    - o texto exato.
- [x] A proposta aparece com "Aprovar" e "Descartar". Aprovada, entra na skill do canal (versão nova, pelo `skill_do_canal`) ou na seção de regras do Wedson da skill `fabrica-videos-dark`, e fica no `CONTEXTO.md`.
- [x] O Claude da Conversa continua sem escrever arquivo: quem grava é o painel, depois do sim.

## Comments

- 08/11/2026, feita no Linux:
  - o pedido da Conversa (`servidor/pedidos/conversa.md`) ensina o Claude a propor: diante de "toda vez", "sempre", "nunca mais" ou "de agora em diante", ele explica em uma ou duas linhas e termina a resposta com a linha `PROPOSTA DE REGRA: {"onde": "canal" ou "fabrica", "o_que_muda": "...", "regra": "..."}`. Ele recebe as regras da Fábrica que já existem, para não repetir;
  - o painel tira essa linha da resposta (`conversa.separar_proposta`) e mostra a proposta no balão do Claude, com Aprovar e Descartar. A linha que o painel não entende vira um aviso na resposta;
  - aprovada, a regra do canal entra numa versão nova da skill do canal, na seção "## Regras pedidas na Conversa" (`skill_do_canal.acrescentar_regra`, com o "o que muda" no histórico). A da Fábrica entra em `skills/fabrica-videos-dark/regras-aprovadas.md` (`servidor/regras_da_fabrica.py`). Os dois ficam anotados no CONTEXTO.md de onde foi aprovada. Dois cliques não gravam duas vezes;
  - as regras da Fábrica ficam num arquivo fora do Git, e não dentro do `SKILL.md`, porque o botão Atualizar para quando um arquivo do Git muda no PC. A `SKILL.md` manda ler esse arquivo, e o painel copia as regras em todo pedido de vídeo, junto da skill do canal;
  - uma skill nova do canal (a etapa 4 rodada de novo, ou a proposta da etapa 12) não apaga a seção das regras pedidas na Conversa;
  - o Claude da Conversa continua só lendo (`so_leitura`): quem grava é o painel, depois do sim.
- 08/11/2026, revisão (padrões e spec), corrigida no mesmo dia:
  - o painel entende a proposta com os tropeços comuns do Claude (negrito, crases, JSON em várias linhas ou na linha de baixo, ponto no fim, "Fábrica" com acento). Tudo da marca em diante sai do balão; proposta que ele não entende, ou mais de uma, vira aviso;
  - aprovar de novo não duplica a regra (as duas gravações ignoram a que já está lá), e marcar a proposta nunca derruba o painel;
  - o arquivo de regras da Fábrica aguenta ser salvo vazio ou em ANSI pelo Bloco de Notas, e é gravado de uma vez (arquivo temporário);
  - a seção "Regras pedidas na Conversa" é do painel: a etapa 4 ou a 12 não a apagam nem duplicam. Uma regra da Conversa não zera a revisão dos 30 dias, e a skill é gravada uma versão de cada vez (trava);
  - as regras da Fábrica vão também nos pedidos das etapas do canal (3 a 5), e a regra do canal aprovada na Conversa de um vídeo fica também no CONTEXTO.md do canal;
  - uma proposta estragada no `conversa.json` não derruba a conversa; uma rota só para aprovar e descartar.
- Fica para depois (não pedido nesta tarefa): ver e tirar as regras pela tela. Hoje a regra do canal volta pela versão anterior em `skill/versoes/`, e a geral sai apagando a linha em `regras-aprovadas.md`. As sessões do Claude Code fora do painel usam a cópia da skill que o instalador fez em `~/.claude/skills`, que só recebe o arquivo de regras quando o instalador roda de novo.
