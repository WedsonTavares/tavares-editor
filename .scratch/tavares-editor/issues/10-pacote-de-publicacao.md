# 10: Pacote de publicação

**O que construir:** com o vídeo final aprovado, o painel monta o pacote para você subir: título, descrição, tags e capa, todos passados pelo humanizer, com um botão de copiar em cada campo e um botão que abre o YouTube Studio na página de envio. O painel não envia nada ao YouTube.

**Bloqueado por:** 09.

**Status:** ready-for-agent

- [ ] A etapa 11 gera título, descrição (com capítulos no formato Longo), tags e, no formato Longo, a capa, por um pedido versionado que usa o humanizer. Tudo fica gravado na pasta do vídeo.
- [ ] A API devolve cada campo separado, e a tela tem botão de copiar em cada um.
- [ ] Todo pacote traz o lembrete de marcar "conteúdo alterado ou sintético".
- [ ] "Abrir YouTube Studio" abre a página de envio pelo adaptador do sistema.
- [ ] Nenhuma chamada de envio ao YouTube existe no código.
