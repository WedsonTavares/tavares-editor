# 49: O painel protegido do Claude que ele mesmo roda e abre (tudo liso)

**O que construir:** pedido do Wedson em 10/11, depois de o Atualizar travar: "era pra ter atualizado apenas; quem moveu e por quê?" e "corrija esses erros e não deixe acontecer de novo, inclusive os motivos que levaram a tentar alterar; deixe tudo liso".

**O que aconteceu (registros das contas do painel, 10/11):** às 00:38, o Claude do quadro-chave do vídeo 11 ("Como César prendeu um exército dentro de dois muros?") tentou gerar o projeto.json por um script Python; as etapas não têm terminal, ele foi barrado três vezes e a etapa falhou. Às 00:43, o Wedson abriu o Claude Code pela pasta do vídeo para perguntar por quê. Esse terminal, em modo automático, tentou mudar as permissões da conta (o Claude Code barrou) e, à 01:02, com o "sim pode fazer" do Wedson, editou `servidor/pedidos/quadro-chave-mapa.md` no painel instalado. O Atualizar parou por causa dessa mudança local. O aviso que ele escreveu (projeto.json direto com Write, sem script) foi levado à versão oficial (b95acdd). Nos mesmos registros, de 41 rodadas cujo pedido cita o humanizer, só 11 carregaram a skill; o roteiro do vídeo 11 pulou.

**Bloqueado por:** nada.

**Status:** done (10/11)

- [x] As etapas nem veem o terminal: o Claude roda com `--disallowedTools Bash,PowerShell` e um aviso de como trabalhar sem eles (Write e Edit, inclusive no CONTEXTO.md; nunca script). A Conversa, que só lê, também perde o PowerShell.
- [x] O humanizer é conferido pelo painel: o executor anota as skills que o Claude carregou; no roteiro, na rodada de corte do Short e no pacote, se o humanizer não foi carregado, o painel pede de novo na mesma sessão (`pedidos/humanizer-faltou.md`). Se ele pular de novo, a etapa falha com o motivo.
- [x] O terminal aberto pelo painel nasce com `--settings` (`terminal-do-painel.json`, na pasta de dados): só escreve na pasta em que abriu (`blockWritesOutsideWorkingDirectories`) e não edita o código do painel nem os dados (regras `Edit(//c/...)`, que valem também para os comandos de arquivo do terminal).
- [x] Toda conta ganha as regras do painel no `CLAUDE.md` da pasta dela (lido em toda sessão, nas etapas e no terminal): o painel, as contas e os dados não se mexem dali (a mudança no painel é pedida no projeto de desenvolvimento e chega pelo Atualizar), sem terminal nas etapas, humanizer em todo texto publicado. Um CLAUDE.md que já existisse é guardado ao lado.
- [x] O Atualizar não trava mais com arquivo mudado no PC: guarda a mudança (o .patch, a cópia de cada arquivo e um LEIA-ME) em `mudancas-guardadas/<data>` da pasta de dados, devolve o arquivo à versão do GitHub e segue. O commit feito só no PC continua parando, antes de tocar em qualquer arquivo.
