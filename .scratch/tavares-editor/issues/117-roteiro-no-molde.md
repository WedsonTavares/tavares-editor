# 117: o roteiro do Atlas novo no molde do Isso Virou História, medido em tempo

**O que construir:** o roteiro do Short do Atlas novo nasce amarrado como os do Isso Virou História (o gancho, o meio, a resposta e o fecho), com o limite em tempo, e não em palavras. Entre uma frase e outra, o espaço fica no meio-termo.

Pedidos do Wedson (15/11), depois da comparação do roteiro do Chile com os 7 Shorts deles:
- "não limitar essas palavras, e sim o tempo [...] como a gente pode limitar o tempo para não passar o tempo, porém as palavras não ficar tão regrada";
- "tem que corrigir na hora de gerar o roteiro [...] essas regrinhas aí de gancho que tem que ser perfeito, do desenrolar, do responder, como é feito no canal dos caras";
- "a gente encaixa a história certinho, e quando terminar a história, a gente faz a pergunta que encaixa com o início do vídeo [...] Não adianta fazer a pergunta final que encaixa com o início se a história do meio pro fim não tá finalizando";
- "as frases tá engatando muito rápido uma na outra [...] tava lento, tava dando uma paradinha [...] não dá para ter um meio termo".

O que a comparação achou no Chile: o fio dos mapuches abriu e não fechou (o Chile aparecia no Estreito por cima da terra deles); a guerra veio sem a causa; faltou o tratado de 1881 com a Argentina, que explica o lado leste; a pergunta relida teve um resumo como resposta ("cresceu pelas pontas"); e o fecho (a marinha da Bolívia) não tinha sido plantado e repetia a fala anterior. Nos 7 deles, o fecho retoma um detalhe dito antes (Königsberg e Kaliningrado, o MIT, as pazes e o Nobel) ou leva a consequência até hoje.

**Status:** feito no código (na cópia de trabalho `tavares-editor-dev`); entra no painel pelo Atualizar.

- [x] **117a. O espaço entre as frases:** 0,35 s depois do ponto (o meio-termo entre os 0,2 s da 116a e os 0,5 s de antes); a cena que corta no meio da frase continua emendada (0,2 s), e as pausas do molde ficam como estão. O motor e a conferência contam igual (`buraco_da_historia`). A nossa voz fala uns 190 palavras por minuto, e a deles, de 145 a 155: a `velocidade` da voz existe, mas mexer nela pede narrar de novo, e fica para o Wedson decidir.
- [x] **117b. O limite em tempo:** `servidor/tempo_de_fala.py` mede o roteiro em segundos, pelas sílabas (0,18 s cada, o lado lento das narrações do Lupa e do Roma, de 0,156 a 0,186) e pelas pausas do molde. No Chile, a medida dá 88,7 s, e a narração deu 82,3 s. O pedido do roteiro do Atlas diz o tempo, sem conta fixa de palavras; passou, uma rodada de corte em segundos que não desamarra a história (`roteiro-no-tempo.md`); ainda passou, a etapa para com o aviso. Os outros visuais continuam em palavras. A tela mostra "medido em tempo de fala, com as pausas" no Atlas.
- [x] **117c. O roteiro no molde deles:** o gancho em duas falas; o meio com a causa de cada passo e sem desvio; todo fio aberto fecha; a pergunta do título volta entre 70% e 85% com uma resposta nova (um resumo não é resposta); o fecho amarra, retomando um detalhe plantado antes ou levando a consequência até hoje; só depois a ponte do laço. A releitura confere tudo isso por escrito no CONTEXTO.md.
- [ ] **117d.** A suíte completa (com a telinha), o commit e o push; o Chile remontado com o espaço novo.
