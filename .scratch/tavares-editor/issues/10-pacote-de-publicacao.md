# 10: Pacote de publicação

**O que construir:** com o vídeo final aprovado, o painel monta o pacote para você subir: título, descrição, tags e capa, todos passados pelo humanizer, com um botão de copiar em cada campo e um botão que abre o YouTube Studio na página de envio. O painel não envia nada ao YouTube.

**Bloqueado por:** 09.

**Status:** done

- [x] A etapa 11 gera título, descrição e tags por um pedido versionado que usa o humanizer (título, descrição e tags). Tudo fica gravado na pasta do vídeo.
- [ ] Formato Longo: a capa e os capítulos com os tempos reais do vídeo. Ficam para a tarefa 14, junto com o motor do documentário (hoje o pedido só tira os capítulos das seções do roteiro).
- [x] A API devolve cada campo separado, e a tela tem botão de copiar em cada um.
- [x] Todo pacote traz o lembrete de marcar "conteúdo alterado ou sintético".
- [x] "Abrir YouTube Studio" abre a página de envio pelo adaptador do sistema.
- [x] Nenhuma chamada de envio ao YouTube existe no código.

## Comments

- 07/11/2026:
  - Depois da aprovação do vídeo final, o pacote sai sozinho: título, descrição e tags (`pacote.json`), pelo pedido `servidor/pedidos/pacote.md`, com o humanizer.
  - O painel confere os limites do YouTube: título até 100 caracteres, descrição até 5.000 e sem `<` nem `>`, tags somando até 500.
  - A aba Pacote tem copiar em cada campo, os lembretes (conteúdo sintético) e o link para a página de envio do YouTube.
  - Um teste garante que o código não tem nenhum envio ao YouTube.
  - A capa fica para o formato Longo (tarefa 14, motor do documentário). No Vertical, o YouTube usa um quadro do próprio vídeo.
