# 11: Chave do YouTube e métricas

**O que construir:** cada perfil guarda a própria chave da YouTube Data API, com um guia passo a passo para criá-la. Na etapa 12, você cola o link do vídeo publicado e vê views, curtidas e comentários, preenche retenção e taxa de cliques, e o canal mostra o placar dos vídeos testados com a regra da Fábrica.

**Bloqueado por:** 10.

**Status:** ready-for-agent

- [ ] Salvar a chave grava na pasta de dados do perfil. A API só devolve a chave mascarada (início e fim).
- [ ] O guia da chave na tela tem o link direto de cada passo no Google Cloud e diz o que deve aparecer em cada um.
- [ ] Na etapa 12, colar o link lê views, curtidas e comentários pela API (respostas gravadas nos testes) e guarda com a data.
- [ ] Retenção e taxa de cliques são dois campos digitados.
- [ ] Quando um vídeo valida, o painel propõe uma atualização da skill do canal com o que funcionou. Ela só entra com aprovação.
- [ ] Placar do canal: vídeos testados, os números de cada um e a regra de testar de 10 a 15 vídeos. Nos canais Vertical, também o lembrete da regra de monetização que vale a partir de 01/02/2027.
- [ ] Contador da cota diária por perfil (busca = 100 unidades, leitura = 1, limite de 10.000), que zera à meia-noite do horário do Pacífico, como o Google.

**Nota (tarefa 15):** o Short 01 já chega com `metricas.json` na pasta do vídeo: lista de `{data, visualizacoes, horas_de_exibicao, inscritos_ganhos, fonte}` (528, 6,2 h e +7 no primeiro dia). A etapa 12 deve ler e continuar esse arquivo.
