# Tavares Editor: rodada 1 de perguntas

Formato do grilling (mattpocock/skills). Cada pergunta traz a recomendação. Responda "sim" para aceitar todas, ou só o número com a mudança.

❓ **Q1 – Onde roda**: o painel roda no próprio PC. É um servidor local com a tela no navegador (http://localhost), aberto por um atalho na Área de Trabalho, que fecha quando você fecha. Um site na internet não daria certo, porque o painel precisa mexer nas pastas, no VoiceStudio, no FFmpeg e no terminal.

➡️ Sim, local no PC com a tela no navegador.

---

❓ **Q2 – Tecnologia**: o "motor" do painel fica em Python (FastAPI), que aproveita direto os motores de vídeo já prontos (`mapa_shorts.py`, `montar_video.py`). A tela fica em React com TypeScript (Vite). Os dados ficam num banco SQLite e nas próprias pastas. A outra opção seria Next.js de ponta a ponta, mas os motores de vídeo são Python.

➡️ Sim, Python + React.

---

❓ **Q3 – Quem faz o trabalho de pensar**: mineração, roteiro, dissecar formato e ajustes de edição ficam com o Claude Code em modo terminal (`claude -p`), com a assinatura e as skills instaladas. O painel dispara cada etapa, mostra o progresso ao vivo e tem um botão "Abrir no terminal" para conversar com o Claude dentro daquela pasta. Voz e renderização rodam direto em Python, sem gastar Claude. A outra opção é uma chave de API paga por uso.

➡️ Sim, Claude Code com a assinatura.

---

❓ **Q4 – Organização**: Nicho → Canal → Vídeo. Cada canal guarda o canal gringo de referência e um formato: "Vertical" (Shorts, Reels e TikTok saem do mesmo arquivo) ou "Longo". Pastas: `Tavares Editor\estudio\<Nicho>\<Canal>\videos\<NN - título>\`.

➡️ Sim.

---

❓ **Q5 – Etapas e portões**:
- Do canal: 1 Minerar, 2 Filtrar, 3 Micropúblico, 4 Dissecar formato, 5 Pautas.
- Do vídeo: 6 Roteiro (com humanizer), 7 Quadro-chave do estilo, 8 Narração no VoiceStudio, 9 Montagem, 10 Ajustes, 11 Pacote de publicação (título, descrição, tags), 12 Métricas e decisão.
- Você aprova só em 5 pontos: canal escolhido, pautas, roteiro, quadro-chave e vídeo final. O resto anda sozinho.

➡️ Sim.

---

❓ **Q6 – Estilos na primeira versão**:
- (a) Mapa ilustrado, o motor do Short 01.
- (b) Documentário narrado com imagens, o motor do Vídeo 01.
- (c) Os estilos do Edit Labs AI, como opcionais, porque dependem do Higgsfield pago.

➡️ Sim, (a) e (b) prontos agora; (c) quando houver conta no Higgsfield.

---

❓ **Q7 – Mineração sem navegador**: chave gratuita da YouTube Data API (cerca de 100 buscas por dia), yt-dlp de reserva, e o Claude filtra pelos critérios da Fábrica. Você cria a chave no Google Cloud; o painel guia.

➡️ Sim.

---

❓ **Q8 – Instalação**: um instalador confere e instala pelo winget o que faltar (Python 3.12, FFmpeg, Node, Git com Git Bash, yt-dlp, Deno, Claude Code) e instala as skills (fabrica-videos-dark, humanizer, mattpocock, Edit Labs). Se o VoiceStudio faltar, avisa. Nada liga sozinho com o Windows.

➡️ Sim.

---

❓ **Q9 – Pasta**: o painel fica em `Tavares Editor`, e o conteúdo que já existe vai para lá organizado por nicho (Nicho Bíblia com o Vídeo 01; Nicho Roma em Mapas com o Short 01). "Videos Dark Tavares" fica intacta até você conferir.

➡️ Sim.

---

❓ **Q10 – Short 01 pendente**: as 18 narrações já estão no VoiceStudio. Termino o Short 01 primeiro, e ele vira o vídeo de teste do painel.

➡️ Sim.

---

❓ **Q11 – Fila**: o painel produz em fila, um vídeo por vez (a placa de vídeo é uma só), com a fila visível e opção de pausar e retomar.

➡️ Sim.

## Respostas do Wedson (07/11/2026)

1. Local.
2. Sim.
3. Sim, com o auxílio das ferramentas dos repositórios que ele mandou (Edit Labs AI, VoiceStudio, humanizer, mattpocock/skills).
4. Sim. Canais numerados, com nome, dentro da pasta do nicho (uma pasta de nicho com várias subpastas de canais numerados). A pasta é escolhida pela tela ao chegar nessa etapa. Ele e a esposa vão usar o painel: os espaços dos dois ficam separados.
5. Sim. Na voz, perguntar qual usar, a partir das vozes que existem no VoiceStudio.
6. Mostrar as opções disponíveis para ele escolher por elas.
7. Sim, mas quer saber o que é mais eficaz: a busca automática pelo terminal ou a da API.
8. Sim. O que estiver faltando é instalado, sempre pedindo permissão.
9. Sim, mas ele não gostou do Vídeo 01 da Bíblia: ficou ruim.
10. Fazer primeiro o restante, tudo organizado.
11. Sim.

Desdobramentos na rodada 2: `docs/perguntas-rodada-2.md`.
