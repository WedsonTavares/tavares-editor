# 19: Verificação no Windows e Short 02 pelo painel

**O que construir:** a conferência da versão 1 no pcprincipal, de verdade, e o Short 02 (primeira pauta do Roma em Mapas) feito do começo ao fim pelo painel, como primeiro teste. A decisão Q19 previa o Short 01, mas ele foi renderizado fora do painel em 07/11. Precisa do Wedson no Windows.

**Bloqueado por:** 09, 10, 15, 16, 17.

**Status:** ready-for-human

- [ ] Instalador rodado no pcprincipal, pedindo permissão item a item: os acentos aparecem certos na janela, cada winget termina, e o programa instalado aparece na lista sem precisar reabrir.
- [ ] O instalador cria o atalho Tavares Editor (com o ícone da claquete) e rodar de novo não pergunta nada.
- [ ] A tela Programas mostra as mesmas versões que o instalador, e o Instalar de um programa que falta funciona (o Windows pede permissão de administrador quando precisa).
- [x] As skills aparecem nas contas do Claude: `dir` na pasta de cada conta mostra `skills <JUNCTION>`, e o Claude da etapa segue a fabrica-videos-dark e o humanizer. (09/11: as três contas com `skills` e `projects` como junção; o CONTEXTO.md do Short 03 registra o humanizer)
- [ ] O atalho abre o console minimizado e o Chrome em modo aplicativo (o Edge fica de reserva). "Fechar painel" e o X desligam o servidor.
- [ ] A janela de pastas, "Abrir pasta", "Abrir no terminal" e "Abrir YouTube Studio" funcionam.
- [ ] O PC não suspende durante a montagem.
- [x] VoiceStudio de verdade: lista de vozes, Ouvir e narração com a voz IA. (09/11: Shorts 02 e 03 narrados pela voz de verdade; a conferência achou e o Wedson corrigiu o texto da amostra da "IA top")
- [x] A montagem final usa NVENC (o log não traz o aviso de CPU). (09/11: "Codificação: NVENC (placa)" na conferência dos Shorts 02 e 03)
- [x] "Atualizar" funciona com o login do GitHub pelo Git Credential Manager. (09/11: o Wedson atualizou pelo botão depois dos pushes do dia)
- [x] Short 01 trazido pela migração e aparecendo como vídeo pronto. (09/11: `01 - Piratas` com o MP4, o pacote e as métricas)
- [x] Short 02 feito pelo painel do roteiro ao pacote: quadro-chave, narração, montagem, aprovação final e pacote. O Wedson assiste e aprova. (09/11: o vídeo 03 tem o vídeo final e o pacote; o Short 03, vídeo 05, também)
- [ ] Perfil da esposa criado, sem enxergar nada do perfil do Wedson.
- [ ] Contas do Claude: "Entrar" em cada conta (Wedson, Wedson 81, Dini), `/login` no terminal, a conta aparece "Livre" com o e-mail. A pasta `projects` de cada conta é uma junção para a pasta de conversas compartilhada (`dir` mostra `<JUNCTION>`).
- [ ] Rodízio de verdade: quando uma conta bate no limite numa etapa, a etapa continua na próxima, com a mesma sessão.
- [ ] O PC não suspende durante a narração e a montagem, e volta a suspender depois (Opções de energia, ou `powercfg /requests` mostra o pedido do painel).
- [ ] Botão de like no documentário (tarefa 31): num documentário com a frase do like no roteiro, com o VoiceStudio aberto, o botão entra na palavra do like, no canto de baixo à direita, com o pop e o clique, e não tapa a legenda.
- [ ] Banco de assets (tarefa 25): depois da montagem de um documentário, as imagens aparecem no banco (ícone de imagens no Estúdio) com a licença; o vídeo seguinte do mesmo tipo reaproveita uma sem baixar.
**Os dois itens abaixo são do perfil da Dini** (09/11: os canais do Wedson são todos dark, sem rosto; o material com gravação é dela).

- [ ] Cortes verticais e versões de gancho (tarefa 24): um Longo do meu material com a opção marcada vira os filhos verticais no mesmo canal; num vídeo aprovado, "Fazer 3 versões de gancho" cria as irmãs e o placar compara.
- [ ] Vídeo com o meu material (tarefas 20 a 23), pelo painel do envio ao pacote, com a 8M (quadro-chave) e a 9M (montagem) pela NVIDIA: mandar uma gravação de verdade, com o seu rosto, pela aba Material; a 6M mede e transcreve; o motor de edição (`motores\edicao\editar_material.py "<pasta>" --rapido`) monta pela NVIDIA, o corte vertical segue o rosto, a legenda sai em Montserrat Black e a `timeline_premiere.xml` abre no Premiere com os cortes.
