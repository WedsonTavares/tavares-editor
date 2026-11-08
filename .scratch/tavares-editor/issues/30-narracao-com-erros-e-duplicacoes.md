# 30: Narração com erros e duplicações

**O que construir:** relato do Wedson em 08/11, no Short 02: "a IA está dando erros na narração, duplicações". Investigar no pcprincipal, com o VoiceStudio e o áudio de verdade (no Linux a narração é de mentira).

**Bloqueado por:** 19 (precisa do pcprincipal).

**Status:** ready-for-human (investigar junto com o Wedson)

- [ ] Reproduzir: abrir o vídeo, aba Narração, ouvir cada parte e anotar qual cena tem o erro, o que a voz disse e o que devia dizer.
- [ ] Ver se a conferência acusou: `audio/conferencia.json` (ou a lista da aba Narração) traz a nota e os motivos de cada parte. `servidor/conferencia.py: diferencas` acusa palavra trocada, pulada ou acrescentada, mas só com 3 letras ou mais. Uma repetição de palavra curta ("e e", "de de") passa sem aviso.
- [ ] Hipóteses a conferir:
    - o modelo (omnivoice, num_step 32) repete trechos em falas longas ou com pontuação estranha;
    - a fala de uma cena quebra no meio da frase;
    - a duração estranha que a conferência pede para ouvir.
- [ ] Corrigir com teste: se a repetição curta for o problema, `diferencas` passa a acusar a repetição de qualquer palavra; se for a fala, o pedido do quadro-chave (`servidor/pedidos/quadro-chave-mapa.md`) orienta a quebra.
- [ ] Refazer só a parte errada: aba Narração, "Refazer esta parte". Já existe.
