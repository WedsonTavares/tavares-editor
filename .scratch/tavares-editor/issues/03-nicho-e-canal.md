# 03: Nicho e canal com pastas numeradas

**O que construir:** dentro do perfil, criar nichos e canais e ver tudo na árvore do Estúdio. O nicho é uma pasta com o nome; os canais são pastas numeradas dentro dele. Ao criar o canal, você informa o canal gringo modelo e escolhe o formato, o estilo (na lista com a situação de cada um) e a voz (lista do VoiceStudio, com o botão Ouvir).

**Bloqueado por:** 02.

**Status:** ready-for-agent

- [ ] Criar nicho cria a pasta com o nome limpo para o Windows dentro da pasta do perfil, ou na pasta escolhida, e grava o manifesto com o id.
- [ ] Criar canal cria `01 - <nome>`, depois `02 - <nome>`. O número segue o maior que já existe, mesmo com pasta criada à mão.
- [ ] Nomes com `<>:"/\|?*`, nomes reservados (CON, NUL, COM1...) e ponto ou espaço no fim são corrigidos.
- [ ] Caminho fora da pasta do perfil, ou de uma pasta escolhida pela janela, é recusado.
- [ ] O canal guarda o canal modelo, o formato (Vertical ou Longo), o estilo e a voz.
- [ ] O catálogo de estilos devolve os 7 estilos com a situação: 1 e 2 disponíveis, 3 "versão 2", e de 4 a 7 "precisa do Higgsfield conectado".
- [ ] A lista de vozes e a amostra vêm do VoiceStudio (falso nos testes). Com ele fechado, a API devolve o aviso "Abra o VoiceStudio e espere Motor pronto".
- [ ] Um perfil não enxerga os nichos e canais do outro.
- [ ] Tela: árvore do Estúdio, formulários de nicho e de canal, botão Ouvir e "Abrir pasta".
