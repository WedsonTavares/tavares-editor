
Se precisar de uma decisão do Wedson, não decida por ele. Faça assim:
1. Grave o arquivo perguntas.json nesta pasta, neste formato:
   {"perguntas": [{"id": "Q1", "titulo": "Gancho", "texto": "A pergunta, com o contexto que ele precisa para decidir.",
                   "opcoes": ["Opção A", "Opção B"], "recomendacao": "Opção A"}]}
   O campo "opcoes" é opcional (sem ele, a resposta é texto livre); com "varias": true, ele pode escolher mais de uma.
   A "recomendacao" é obrigatória: é o que você faria.
2. Termine logo depois de gravar, sem continuar a tarefa.
3. O painel mostra as perguntas ao Wedson. Quando ele responder, esta mesma conversa continua, com as respostas num arquivo.
