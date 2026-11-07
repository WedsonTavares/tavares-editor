# 03: Nicho e canal com pastas numeradas

**O que construir:** dentro do perfil, criar nichos e canais e ver tudo na árvore do Estúdio. O nicho é uma pasta com o nome; os canais são pastas numeradas dentro dele. Ao criar o canal, você informa o canal gringo modelo e escolhe o formato, o estilo (na lista com a situação de cada um) e a voz (lista do VoiceStudio, com o botão Ouvir).

**Bloqueado por:** 02.

**Status:** done

- [x] Criar nicho cria a pasta com o nome limpo para o Windows dentro da pasta do perfil, ou na pasta escolhida, e grava o manifesto com o id.
- [x] Criar canal cria `01 - <nome>`, depois `02 - <nome>`. O número segue o maior que já existe, mesmo com pasta criada à mão.
- [x] Nomes com `<>:"/\|?*`, nomes reservados (CON, NUL, COM1...) e ponto ou espaço no fim são corrigidos.
- [x] Caminho fora da pasta do perfil, ou de uma pasta escolhida pela janela, é recusado.
- [x] O canal guarda o canal modelo, o formato (Vertical ou Longo), o estilo e a voz.
- [x] O catálogo de estilos devolve os 7 estilos com a situação: 1 e 2 disponíveis, 3 "versão 2", e de 4 a 7 "precisa do Higgsfield conectado".
- [x] A lista de vozes e a amostra vêm do VoiceStudio (falso nos testes). Com ele fechado, a API devolve o aviso "Abra o VoiceStudio e espere Motor pronto".
- [x] Um perfil não enxerga os nichos e canais do outro.
- [x] Tela: árvore do Estúdio, formulários de nicho e de canal, botão Ouvir e "Abrir pasta".

## Comments

- 07/11/2026: conferida pela tela no Linux, com um VoiceStudio falso na porta 3900: perfil, nicho, canal e Inspetor. Detalhes:
  - o nicho guarda `nicho.json` e o canal guarda `canal.json`;
  - estilo indisponível, ou de outro formato, é recusado com o motivo;
  - a barra superior mostra se o VoiceStudio está pronto;
  - "Abrir pasta" só abre pastas do estúdio.
- 07/11/2026, revisão (padrões e especificação), corrigido no mesmo dia:
  - corrida na numeração: agora há uma trava, e um pedido duplicado vira 409, não erro 500;
  - "1914 - Notas" feita à mão não entra mais na numeração (só prefixos de 2 ou 3 dígitos);
  - `con.txt` agora vira `con_.txt`;
  - um nicho não pode mais ficar no estúdio de outro perfil;
  - `abrir-pasta` só abre pasta, nunca arquivo;
  - falha de disco não deixa pasta órfã e devolve a mensagem em português;
  - o caminho inteiro tem limite;
  - o idioma da voz fica guardado no banco;
  - o VoiceStudio confere o `/health`, e um 404 em `/profiles` conta como fechado;
  - o VoiceStudio falso virou servidor HTTP, para os testes do adaptador;
  - um botão Ouvir por voz;
  - o contraste dos estilos indisponíveis passou a ser AA.
- Decisão: o nicho ganhou uma descrição opcional (história 34), gravada no `nicho.json` e no `CONTEXTO.md`, nunca no nome da pasta.
- Ficou para depois: o exemplo de cada estilo no catálogo (imagem) e checar o perfil nas rotas de canal (mesmo PC, sem senha, por decisão).
