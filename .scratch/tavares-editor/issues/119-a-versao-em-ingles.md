# 119: o canal em inglês e a versão em inglês do vídeo

**O que construir:** o mesmo vídeo em dois canais, o brasileiro e o americano. O vídeo nasce no canal brasileiro, como sempre; depois de aprovado, um botão faz a versão em inglês no canal irmão: as mesmas imagens, a mesma edição, os mesmos sons e a mesma música; a fala e os cartões são **adaptados** para o americano (a cultura, as piadas, as referências, as medidas), e não traduzidos ao pé da letra.

Pedido do Wedson (16/11): "eu quero criar dois canais. Um para gringa para postar o mesmo conteúdo na gringa e outro aqui pro Brasil, ou seja, o mesmo conteúdo só muda a narração e a tradução." E depois: "ela deve pegar cultura americana, trocadilhos americanos, coisas americanas, tudo adaptado para eles [...] como é que a gente pode fazer isso sem tocar no que a gente já tem hoje [...] com uma qualidade excelente que dê certo aqui e dê certo lá." E: "Vamos avançar então. Muito cuidado, não toque em nada do que já está feito aí."

**Status:** feito no código (na cópia de trabalho); falta o primeiro vídeo de verdade (o canal irmão ainda não existe)

## O que não muda (a trava)

- Os canais de hoje (Lupa no Mapa, Roma em Mapas e os outros) não veem nada novo: o botão de criar o irmão só aparece no canal do Material dinâmico, e sem canal irmão nada mais aparece.
- Os pedidos em português não mudam uma letra. Tudo o que é novo fica em arquivos novos (`servidor/versao_em_ingles.py`, `servidor/pedidos/versao-em-ingles.md`, `servidor/pedidos/revisor-americano.md`, a tela `VersaoEmIngles.tsx`).
- O código de hoje só ganha desvios que começam com "se o vídeo é a versão em inglês" (`relacao = 'idioma'`): a decupagem, os ajustes e o pacote. O vídeo brasileiro passa pelo mesmo caminho de sempre.
- O idioma vem do canal, nunca do perfil da voz (a proteção do Short 02 continua: o "IA" marcado como English não muda a narração em português).

## Como funciona

1. **O canal irmão em inglês** (na página do canal brasileiro): nome e voz do VoiceStudio. O painel cria o canal no mesmo nicho, com o mesmo formato, estilo e canal modelo, o idioma "en" e o apontador para o canal brasileiro.
2. **"Fazer a versão em inglês"** (no vídeo brasileiro com o vídeo final aprovado, no jeito "com o meu material"): cria o vídeo no canal irmão, com o mesmo material (as mídias com link físico no disco, sem copiar; os JSON copiados) e a decupagem do original guardada ao lado. A 6M já vem feita; a 7M entra na fila.
3. **A 7M da versão é a adaptação:**
   - o Claude, como roteirista americano, escreve `versao-em-ingles.json`: a fala em inglês de cada trecho (a mesma imagem), os cartões em inglês, o que a frase diz em português e por que mudou;
   - um revisor americano, numa conversa à parte, aponta o que soa traduzido, o jeito brasileiro, a piada que não pega, a referência que o americano não entende, a medida não convertida; o que ele apontar volta para o roteirista (até 2 rodadas);
   - o texto passa pelo humanizer;
   - o VoiceStudio narra cada trecho em inglês, com a voz do canal irmão, e transcreve em inglês (a legenda);
   - o painel monta a decupagem em inglês: o trecho passa a tocar a narração nova, e o que está por cima (as cenas de apoio, os cartões, os emojis, os sons, o zoom) acompanha o tempo novo;
   - o lado a lado (o original, o inglês, o que diz em português e por quê) vai para a Conversa e para a tela da versão. Você aprova a 7M.
4. Daí em diante, é o caminho de sempre: o quadro-chave (8M), a montagem (9M), o vídeo final (10) e o pacote (11), este todo em inglês americano, com a pesquisa do autocompletar dos EUA.

## O que fica de fora nesta primeira versão

- O vídeo de pauta (o mapa e o documentário): a mesma ideia serve, mas depende do motor do mapa transcrever em inglês; fica para quando um canal do mapa pedir.
- O trecho com fala gravada no vídeo (a câmera ou a gameplay com o microfone): a voz em inglês não casa com a boca. A versão recusa e explica; para o canal em dois idiomas, a narração entra como áudio.
- Mudar a fala no vídeo final (10): a fala em inglês muda pela correção da 7M, que narra de novo.

## Tarefas

- [x] **119a. A régua americana:** os Shorts americanos de GTA narrados mais vistos, medidos com a mesma régua do Isso Virou História (a fala, as pausas, os cortes, os sons), viram as regras de ritmo do pedido da adaptação.
- [x] **119b. O canal irmão em inglês:** as colunas `idioma` e `irmao_id` no canal; a rota e a tela que criam o irmão.
- [x] **119c. A versão em inglês do vídeo:** a rota e o botão; o vídeo no canal irmão com o material por link físico; as recusas (não aprovado, não é do meu material, já feita, sem canal irmão).
- [x] **119d. A adaptação (7M):** o pedido do roteirista americano, a conferência da resposta, o revisor americano, o humanizer, a narração e a transcrição em inglês, a decupagem em inglês e o lado a lado.
- [x] **119e. O resto em inglês:** os ajustes mantêm os cartões em inglês; o pacote sai em inglês americano, com o autocompletar dos EUA e a ficha do canal em inglês.
- [ ] **119f.** A suíte, o commit e o push.

## Comments

**16/11, a régua americana (119a).** Os Shorts de GTA narrados mais vistos que achei (yt-dlp, sem gastar cota): três do Sernando ("BUSTING 20 MYTHS IN GTA 5!", 43 mi; "ONLY 1% of all GTA players know this SECRET LOCATIONS", 17 mi; "BUSTING 15 MYTHS IN GTA 5!", 15 mi), medidos com a régua do Isso Virou História (a voz separada pelo Demucs, o texto pela legenda automática). Também baixei e medi outros 3 (chops, Jaden Williams e GTA Guides), mas eles são diálogo de jogo, esquete e humor sem narração, e ficaram fora da mediana.

| medida | mín | mediana | máx |
|---|---|---|---|
| duração (s) | 59,1 | 59,4 | 59,5 |
| palavras por minuto (na fala) | 193 | 197 | 218 |
| respiro entre falas (s, mediana) | 0,07 | 0,08 | 0,11 |
| cortes secos | 26 | 40 | 61 |
| efeitos sonoros fortes | 13 | 13 | 14 |
| efeitos junto de algo na tela | 77% | 85% | 86% |
| voz acima da música (dB) | 10,1 | 11 | 14,1 |
| a música sobe nas pausas (dB) | 5,4 | 6,6 | 7,7 |
| volume (LUFS) | -12,6 | -11,8 | -11,7 |

Bem mais rápido que o Isso Virou História (155 a 181 palavras por minuto, 0,15 s de respiro). O pedido da adaptação leva o ritmo (~3,3 palavras por segundo no tempo de cada trecho), e a narração de cada trecho começa 0,05 s antes da primeira palavra e termina 0,12 s depois da última (uns 0,17 s entre as falas). A edição (os cortes, os efeitos, a música) é a do vídeo brasileiro: a régua só muda a fala.
