# Tavares Editor: rodada 5 de perguntas (contexto e vídeo com o seu material)

Nasce de dois pontos da rodada 4: o contexto de cada pasta não pode se perder, e o Wedson quer criar vídeos a partir do material que ele mesmo grava. As regras citadas vêm da transcrição 4 ("Automatizei 100% a edição dos meus vídeos com Claude Code"). Responda "sim" para aceitar todas, ou o número com a mudança.

❓ **Q35 – O contexto nunca se perde**: cada pasta (nicho, canal, vídeo) guarda um `CONTEXTO.md` com o que foi decidido, as aprovações com os comentários, o estado e o próximo passo, no formato do `handoff` do mattpocock. Toda etapa do Claude lê o contexto do canal e do vídeo antes de começar e atualiza o arquivo no fim. Assim, trocar de conta, de sessão ou de PC não apaga nada, e retomar a conversa passa a ser só um extra.

➡️ Sim.

---

❓ **Q36 – As regras do canal viram skill**: o que a etapa 4 (dissecar formato) aprende vira uma skill do canal, guardada na pasta do canal e com versões. Entram a estrutura do roteiro, os ganchos e o ritmo, e também o DNA visual, como na transcrição 4: fundo, assets, legenda, corte, cores e movimento. Todo vídeo do canal segue essa skill, nos dois jeitos de criar. Quando um vídeo valida na etapa 12, o painel propõe atualizar a skill com o que funcionou.

➡️ Sim.

---

❓ **Q37 – Dois jeitos de criar um vídeo**: em "Novo vídeo", o painel pergunta:
- (a) **a partir de uma pauta**: o fluxo de hoje (roteiro, quadro-chave, narração, montagem);
- (b) **a partir do meu material**: você grava e junta o material, e o Claude edita.

Os dois terminam igual: ajustes, vídeo final, pacote e métricas. Um não muda nada no outro.

➡️ Sim.

---

❓ **Q38 – Etapas do "meu material"**:
- **Material**: você põe os arquivos na pasta `material/` do vídeo, ou arrasta na tela. O painel lista os arquivos, mede cada um e transcreve as falas com o tempo de cada palavra, pelo VoiceStudio.
- **Decupagem**: o Claude propõe o corte (o que fica; o que sai, como erros, repetições e silêncios; e a ordem) num roteiro de edição que segue a skill do canal. Você aprova.
- **Quadro-chave**: um quadro no estilo do canal (enquadramento, legenda e elementos). Você aprova.
- **Montagem**: cortes, legenda palavra por palavra, enquadramento e zoom de ênfase, cenas de apoio (B-roll) tiradas do seu material e do banco de assets, e música. Sai em 1080p com NVENC, com a timeline do Premiere para retoques.
- Depois, igual ao outro jeito: ajustes, vídeo final, pacote e métricas.

➡️ Sim.

---

❓ **Q39 – O que você vai gravar**: o material pode misturar tudo: você falando para a câmera, a tela do PC, uma narração só em áudio, fotos e vídeos seus. No formato Vertical, o enquadramento acompanha o rosto de quem fala. Também dá para usar o layout da transcrição 4, com você embaixo e a animação passando em cima.

➡️ Sim, aceitar tudo misturado.

---

❓ **Q40 – Motor da edição**:
- (a) **Motor próprio e grátis**: FFmpeg, mais a transcrição do VoiceStudio, mais as decisões do Claude, mais a detecção de rosto do OpenCV (grátis). Faz cortes, legenda, enquadramento, zoom, B-roll e música, e gera o MP4 e a timeline do Premiere.
- (b) **Edit Labs** (decupagem inteligente e cortes): já faz isso, mas exige o Higgsfield.

➡️ (a) na versão 1. O (b) entra como opção quando houver Higgsfield.

---

❓ **Q41 – Um material, vários vídeos**: na decupagem, a opção "tirar também cortes verticais" gera Shorts e Reels a partir do mesmo material do vídeo longo. Nos dois jeitos de criar, a opção "3 versões com ganchos diferentes" muda só o começo, para validar mais rápido, como recomenda a transcrição 4.

➡️ Sim.

---

❓ **Q42 – Banco de assets do canal**: imagens, ícones, trechos e músicas usados num vídeo vão para o banco do canal (`assets/`), classificado pelo Claude. Os próximos vídeos procuram ali antes de baixar ou gerar de novo, também como na transcrição 4.

➡️ Sim.

## Respostas do Wedson (07/11/2026)

- Q35: sim.
- Q36: sim, com ressalva: "os conteúdos virais se atualizam muito rápido, então a busca de canais deve ser sempre precisa". Virou o módulo de frescor (mineração com prazo de 7 dias e checagem do que cresceu antes de cada lote de pautas).
- Q37: sim.
- Q38: pasta separada dentro do vídeo, com os materiais organizados, e campos na tela para arrastar mídias, fotos e músicas. Decisão: `material/` com `gravacoes`, `audios`, `fotos`, `musicas` e `outros`, e um campo de arrastar por tipo.
- Q39: sim, mas só quando ele escolher não seguir a criação automática.
- Q40: "não sei escolher". Decisão: motor próprio e grátis (regra de não gastar sem perguntar). O Edit Labs fica para quando houver Higgsfield.
- Q41: sim.
- Q42: sim, "com opção de reaproveitamento futuro". Decisão: o banco fica no perfil, compartilhado entre os canais.
