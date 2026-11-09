# 37: A skill da Fábrica sem instrução velha no caminho (sem tirar regra)

**O que construir:** a skill `fabrica-videos-dark`, que o Claude lê em toda etapa do painel, ainda traz instruções de antes do painel que contradizem o pedido da etapa: ler e atualizar o ANOTACOES.md na pasta principal, copiar a pasta do vídeo anterior, entregar o .bat em vez de rodar a montagem, a voz "IA" fixa. O Wedson pediu que nenhuma regra saia.

**Bloqueado por:** nada.

**Status:** done (09/11, no pcprincipal)

- [x] Uma seção no começo diz o que vale dentro do painel: o pedido da etapa manda nas pastas e nos arquivos, a voz é a confirmada na etapa 8, as perguntas seguem o pedido.
- [x] As instruções da produção manual continuam na skill, numa seção própria ("fora do painel"), sem apagar nada.
- [x] Entram as regras de qualidade do visual do mapa: mostrar o assunto (lago, túnel, rota) com os elementos certos, um painel por vez, cada elemento na palavra que fala dele.
