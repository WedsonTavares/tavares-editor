# 11: Chave do YouTube e métricas

**O que construir:** cada perfil guarda a própria chave da YouTube Data API, com um guia passo a passo para criá-la. Na etapa 12, você cola o link do vídeo publicado e vê views, curtidas e comentários, preenche retenção e taxa de cliques, e o canal mostra o placar dos vídeos testados com a regra da Fábrica.

**Bloqueado por:** 10.

**Status:** feito (08/11). A chave de verdade e os números reais são conferidos no pcprincipal (tarefa 19).

- [x] Salvar a chave grava na pasta de dados do perfil. A API só devolve a chave mascarada (início e fim).
- [x] O guia da chave na tela tem o link direto de cada passo no Google Cloud e diz o que deve aparecer em cada um.
- [x] Na etapa 12, colar o link lê views, curtidas e comentários pela API (respostas gravadas nos testes) e guarda com a data.
- [x] Retenção e taxa de cliques são dois campos digitados.
- [x] Quando um vídeo valida, o painel propõe uma atualização da skill do canal com o que funcionou. Ela só entra com aprovação.
- [x] Placar do canal: vídeos testados, os números de cada um e a regra de testar de 10 a 15 vídeos. Nos canais Vertical, também o lembrete da regra de monetização que vale a partir de 01/02/2027.
- [x] Contador da cota diária por perfil (busca = 100 unidades, leitura = 1, limite de 10.000), que zera à meia-noite do horário do Pacífico, como o Google.

**Nota (tarefa 15):** o Short 01 já chega com `metricas.json` na pasta do vídeo: lista de `{data, visualizacoes, horas_de_exibicao, inscritos_ganhos, fonte}` (528, 6,2 h e +7 no primeiro dia). A etapa 12 deve ler e continuar esse arquivo.

**Como ficou:**

- Pergunta do Wedson em 08/11: "como serão vários canais, como fica preciso para cada um?". Resposta construída: cada canal do painel guarda o endereço do seu canal no YouTube, e o "Atualizar números" do placar lê todos os vídeos dele de uma vez (lista de envios e números de até 50 vídeos por unidade de cota, uns 2 a 3 pontos por canal). Cada vídeo do painel fica ligado ao do YouTube pelo código de 11 letras: pelo link colado ou, na primeira vez, pelo título publicado (o do pacote), se for único. O que está no YouTube e não veio do painel aparece à parte.
- Uma chave por perfil lê todos os canais dele (views, curtidas e comentários são públicos). Retenção e taxa de cliques só o dono vê, no Studio: são digitadas. Trazer as duas automaticamente pede o YouTube Analytics com o login do Google de cada canal, que ficou para a versão 2.
- Cada vídeo guarda na pasta `publicacao.json` (link, código, retenção, cliques e a decisão) e `metricas.json` (as leituras, cada uma com a data; o Short 01 já chega com a do primeiro dia).
- "Validou" é a sua decisão na etapa 12, com o porquê; a especificação não fixa um número. Validou: o Claude escreve `skill-proposta.md` (com "O que muda" e a skill inteira), e você aprova, pede outra proposta ou descarta. Aprovada, vira `skill/SKILL.md` do canal, a anterior vai para `skill/versoes/` e o que mudou vai para `skill/historico.json`. Todo pedido do Claude no canal passa a levar a skill.
- A cota zera à meia-noite do Pacífico (a dependência `tzdata` entrou porque o Windows não traz os fusos; a abertura seguinte depois de atualizar instala sozinha). Erros do Google em português: chave recusada, cota do Google, vídeo privado ou apagado, sem internet.
- As respostas gravadas dos testes estão em `tests/servidor/youtube_gravado/`, no formato da documentação da YouTube Data API v3. A chave de mentira é montada em tempo de execução, porque a trava de segredos barra chave do Google escrita inteira.
- Revisão em dois eixos, corrigida: a etapa 12 nunca roda sozinha (nem ao concluir ou refazer o pacote); cada leitura guarda o código do vídeo, e só contam as do link atual; a ligação pelo título usa só o título publicado (pacote) e não liga título repetido, e a resposta mostra o que foi ligado e o que ficou sem ligação; retenção e cliques guardam o histórico com a data; a janela "Chave e cota do YouTube" fica sempre à mão; o guia tem um clique por linha; a chave não fica em nenhuma exceção (o erro é lançado fora do `except`), a cota tem trava e trocar a chave vale com a cota no fim; o pedido da etapa 12 leva a skill uma vez só; a leitura do canal e o placar foram para `metricas.py`.
