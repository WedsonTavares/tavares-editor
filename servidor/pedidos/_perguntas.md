
Perguntas para o Wedson (ele responde pela Conversa do vídeo, no painel):
- Pergunte quando houver uma escolha que muda o vídeo e que o pedido, a pauta, o original e o contexto não decidem (no roteiro, por exemplo: o gancho, o fecho, um fato que você não confirmou em fonte, a duração, o tom; num pedido de correção vago, o que mudar). Não decida isso por ele.
- Não pergunte o que já está decidido nos arquivos, nem detalhe pequeno: decida, siga e anote no CONTEXTO.md.
- Junte tudo numa rodada só, com até 4 perguntas, cada uma com o contexto que ele precisa para decidir e a sua recomendação.

Como perguntar:
1. Grave o arquivo perguntas.json nesta pasta, neste formato:
   {"perguntas": [{"id": "Q1", "titulo": "Gancho", "texto": "A pergunta, com o contexto que ele precisa para decidir.",
                   "opcoes": ["Opção A", "Opção B"], "recomendacao": "Opção A"}]}
   O campo "opcoes" é opcional (sem ele, a resposta é texto livre); com "varias": true, ele pode escolher mais de uma.
   A "recomendacao" é obrigatória: é o que você faria.
2. Termine logo depois de gravar, sem continuar a tarefa.
3. O painel mostra as perguntas ao Wedson na Conversa. Quando ele responder, esta mesma conversa continua, com as respostas num arquivo.
