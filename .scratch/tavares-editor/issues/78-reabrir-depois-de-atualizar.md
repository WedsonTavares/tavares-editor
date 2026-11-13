# 78: o painel abre de novo sozinho depois do Atualizar

**O que construir:** pedido do Wedson em 13/11: "sempre que atualizar, abra de novo sozinho, ok? Hoje tenho que fazer manualmente a abertura do editor sempre que atualizo".

**Status:** done (13/11)

- [x] **A tela.** Depois de aplicar a atualização, ela pede ao servidor para reiniciar (`POST /api/sistema/reiniciar`), mostra "Reabrindo o painel" e fecha a janela velha. Se não der (uma etapa rodando, por exemplo), mostra o motivo e o botão "Fechar o painel agora", como antes.
- [x] **O servidor.** Ele recusa com etapa rodando: é a regra de 12/11, não derrubar nada enquanto alguma coisa está sendo feita. Se não houver etapa rodando, ele pausa a fila e chama a reabertura (`SistemaDoComputador.reabrir_o_painel`). A reabertura é um processo à parte, solto do servidor, para não cair junto com ele. Depois, o servidor fecha como no "Fechar".
- [x] **O ajudante (`servidor/reabrir.py`).** Ele espera o servidor antigo sair e a porta do painel ficar livre (no máximo 60 s) e abre o `ABRIR_PAINEL.bat` numa janela nova, o mesmo caminho do atalho da Área de Trabalho. O `.bat` prepara o que a versão nova mudou (com a janela da barra verde, tarefa 70) e liga o servidor, que abre a janela do painel.
- [x] **O que não muda:** o botão "Fechar" da barra continua só fechando, e nada abre com o Windows.

**A primeira vez:** a atualização que traz esta mudança ainda pede a reabertura à mão, porque quem a aplica é a versão anterior. Das seguintes em diante, o painel abre sozinho.

Testes: `tests/servidor/test_reabrir_depois_de_atualizar.py`.

**A observar:** na suíte inteira de 13/11, `test_perguntas.py::test_dois_cliques_em_responder_nao_quebram_nada` (4 cliques simultâneos no Responder) falhou uma vez. Sozinho e no arquivo dele, passou 8 de 8. É um teste de corrida sem relação com esta tarefa; se voltar a falhar, vale olhar a trava do Responder.
