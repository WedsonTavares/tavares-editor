# Tavares Editor: rodada 2 de perguntas

Nasce das respostas da rodada 1. A numeração continua (Q12 em diante). Responda "sim" para aceitar todas, ou o número com a mudança.

❓ **Q12 – Perfis (você e sua esposa)**: ao abrir, o painel pergunta "Quem está usando?". Cada perfil tem os próprios nichos, canais, pastas, voz padrão e chave do YouTube, e não vê os do outro. Não tem senha, porque é o PC de casa. Programas, motores e fila são os mesmos para os dois. Como a placa de vídeo é uma só, a fila também é: cada item mostra de quem é. Os dois usam o mesmo PC (pcprincipal).

➡️ Sim: mesmo PC, um perfil para cada, sem senha, fila única.

---

❓ **Q13 – Conta do Claude de cada perfil**: o Claude Code consegue guardar um login por perfil (uma pasta de configuração para cada, `CLAUDE_CONFIG_DIR`). Assim, as etapas dela gastam a assinatura dela, e as suas gastam a sua. Se ela não tiver conta, o perfil dela usa a sua, e o limite de uso fica dividido entre os dois.

➡️ Sim: login separado por perfil, com a sua conta como reserva.

---

❓ **Q14 – Pastas**: ao criar cada perfil, o botão "Escolher pasta" abre a janela de pastas do Windows, com a sugestão `Área de Trabalho\Tavares Editor\estudio\<perfil>`. Ao criar um nicho, a pasta já vem preenchida dentro da pasta do perfil, mas dá para escolher outra (outro disco, por exemplo). O nicho fica só com o nome. Canais e vídeos são numerados na ordem em que forem criados:

```
<pasta do perfil>\
  Bíblia e tradições\                              ← nicho
    01 - A Bíblia e as tradições brasileiras\      ← canal
      canal.json   referencia\   pautas.md
      videos\
        01 - Missa de 7º dia\
  História e impérios em mapas\                    ← nicho
    01 - Roma em Mapas\                            ← canal
      videos\
        01 - Piratas\
```

➡️ Sim.

---

❓ **Q15 – Voz**: ao criar o canal, o painel lista as vozes do VoiceStudio (pela API: `GET /profiles`, com a amostra em `/profiles/<id>/audio`), cada uma com o botão Ouvir. A voz escolhida passa a ser a do canal. Em cada vídeo, na etapa de narração, o painel pergunta de novo com a voz do canal já marcada: um clique confirma ou troca. Voz nova (a dela, por exemplo) se cria no próprio VoiceStudio, que pede o consentimento, e depois aparece na lista.

➡️ Sim.

---

❓ **Q16 – Estilos disponíveis**: na criação do canal, o painel mostra esta lista, cada estilo com um exemplo. Os que ainda não funcionam aparecem com o que falta.

| # | Estilo | Formato | Situação | O que precisa |
| --- | --- | --- | --- | --- |
| 1 | Mapa ilustrado (motor do Short 01) | Vertical | Pronto | Nada, é grátis |
| 2 | Documentário com imagens do Wikimedia (motor do Vídeo 01), agora com a trava de um tipo de imagem só | Longo | Pronto, falta a trava | Nada, é grátis |
| 3 | Desenho ilustrado no estilo History In Bold | Vertical e longo | A construir | ComfyUI + FLUX na sua placa, de graça, uns 20 GB de disco |
| 4 | Edit Labs: colagem histórica (20 a 32 s, fotos de época recortadas, caneta vermelha que mede e traça rotas) | Vertical | Pronto no plugin | Higgsfield conectado; gasta crédito só em objeto sem foto livre |
| 5 | Edit Labs: explicador Vox (30 a 60 s, com voz) | Vertical | Pronto no plugin | Higgsfield; a voz pode ser a do VoiceStudio |
| 6 | Edit Labs: documentário de arquivo em papel | Vertical | Pronto no plugin | Higgsfield só para o que faltar; dá para fazer só com material real |
| 7 | Edit Labs: colagem com camadas (anatomia, objeto por dentro) | Vertical | Pronto no plugin | Higgsfield; hoje não é nicho seu |

O plugin do Edit Labs para quando o Higgsfield não está conectado, mesmo nos estilos que quase não gastam crédito. Os cortes de podcast e a decupagem ficaram fora da lista: os dois precisam de vídeo bruto, e cortar vídeo dos outros vai contra a regra da Fábrica.

➡️ Na versão 1 funcionam o 1 e o 2. Do 4 ao 7, eles já aparecem e ligam quando você conectar o Higgsfield. O 3 fica para a versão 2.

---

❓ **Q17 – Mineração (resposta à sua pergunta)**: os dois jeitos são automáticos e rodam no terminal, sem navegador. A diferença está na fonte:

- **API oficial (YouTube Data API)**: não bloqueia e traz os números exatos (data de criação do canal, inscritos, views de cada vídeo). Validar um canal gasta quase nada da cota. O ponto fraco é a busca: são cerca de 100 por dia, e não existe filtro de Shorts, só o de vídeo com até 4 minutos, então vem vídeo comum junto.
- **Busca interna do YouTube pelo terminal (yt-dlp)**: é a mesma busca que achou o Map Extra, com o filtro "Shorts deste mês", e mostra o que o app mostra. Por não ser oficial, quebra quando o YouTube muda, e muitas chamadas seguidas disparam o "confirme que não é um robô", como já aconteceu.

O mais eficaz é usar os dois juntos: achar canais pelas duas buscas e confirmar os números sempre pela API. Sem chave, ou quando a cota do dia acabar, a etapa continua só pelo terminal, mais devagar.

➡️ Sim: as duas buscas juntas, com a validação pela API.

---

❓ **Q18 – Vídeo 01 da Bíblia**: você reprovou pelo visual. O que levo para o painel?

- (a) O canal da Bíblia, com o Vídeo 01 marcado "refazer visual". Aproveito o roteiro e a narração na sua voz (17,5 min) e descarto as imagens e o MP4. O visual sai de novo quando o canal tiver um estilo da Q16.
- (b) Só o canal (modelo, ângulo, pautas), sem o vídeo.
- (c) Nada da Bíblia por enquanto.

➡️ (a), se o roteiro e a narração estiverem bons. Se o vídeo todo ficou ruim, (b).

---

❓ **Q19 – Ordem do trabalho**: entendi a Q10 assim: primeiro o painel e as pastas organizadas. O Short 01 fica para depois e já sai pelo painel, como o primeiro teste.

➡️ Sim.

---

❓ **Q20 – Perguntas no meio de uma etapa**: o `claude -p` roda sem conversa. Quando o Claude precisa de uma decisão sua (por exemplo, escolher entre três pautas), ele grava a pergunta e a etapa para. O painel mostra a pergunta como formulário, no formato destas rodadas e com a recomendação, e a etapa continua de onde parou quando você responde. O botão "Abrir no terminal" continua lá para conversar livremente.

➡️ Sim.

---

❓ **Q21 – Ferramenta de cada etapa**:

- humanizer: roteiro, título, descrição e tags (etapas 6 e 11).
- VoiceStudio: narração e o tempo de cada palavra para a legenda (etapas 8 e 9).
- Edit Labs AI: montagem (etapa 9) quando o canal usa um estilo dele (4 a 7 da Q16). As regras do plugin já batem com as nossas etapas: o quadro aprovado vem antes do vídeo, e a legenda fica por último.
- mattpocock/skills: construir o painel (to-spec, to-tickets, tdd, code-review). Dentro do painel, o grilling conduz a criação do canal e as pautas, com as perguntas da Q20.

➡️ Sim.

## Respostas do Wedson (07/11/2026)

- Q12 a Q17: sim. Na Q14, "tudo organizado".
- Q18: (c), nada da Bíblia por enquanto.
- Q19 e Q20: sim.
- Q21: sim. E pediu: "se houver opções melhores pra isso, me recomende, gratuitas" (resposta na Q22 da rodada 3).

Desdobramentos na rodada 3: `docs/perguntas-rodada-3.md`.
