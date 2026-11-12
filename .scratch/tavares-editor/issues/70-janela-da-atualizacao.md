# 70: a janela da atualização

**O que construir:** pedido do Wedson em 12/11: "na hora de atualizar ele pede duas vezes para fechar o painel, só precisa de uma. E ao abrir de novo, ele começa a carregar o terminal. Poderia colocar uma telinha de atualização mais moderninha, uma barrinha verde de carregamento, como padrão que é, só para não ficar o prompt aparecendo". E também: "não mexa em mais nada".

**Status:** done (12/11)

- [x] **Uma confirmação só.** Na janela "Painel atualizado", o botão "Fechar o painel agora" fecha direto. Antes, ele abria o "Fechar o painel?" de novo. Depois de aplicar, o servidor já pausa a fila, e a atualização nem começa com uma etapa rodando. O botão Fechar da barra continua perguntando como antes.
- [x] **A janela com a barra verde.** Na abertura seguinte, o preparo passa a mostrar uma janela no lugar da saída no console (`servidor/janela_de_preparo.py`, chamado pelo `--preparar` do ABRIR_PAINEL.bat).
  - A janela é a do Windows (tkinter, tema vista). Ela mostra o título, o passo de agora ("Atualizando as bibliotecas do Python", "Baixando as bibliotecas da tela", "Compilando a tela"), a barra verde e a porcentagem.
  - A barra anda sempre, sem passar do passo de agora, e chega a 100% só no fim.
  - O que o pip e o pnpm escrevem vai para `.venv/ultima-preparacao.log`.
  - No Windows Terminal, o console é minimizado para a barra de tarefas, como o do servidor. No console antigo, ele some de vez.
  - Se algo der errado, a janela diz o quê, aponta o arquivo de registro e mostra o botão Fechar. O console volta com as últimas linhas, e o ABRIR_PAINEL espera uma tecla, como antes.
  - Sem nada a preparar, nenhuma janela aparece. Sem o tkinter, fica o console de antes.
- [x] O INSTALAR.bat, o atalho e o resto do ABRIR_PAINEL.bat não mudaram.

Conferido no pcprincipal: a janela no meio, no fim e no erro. Também rodou o preparo de verdade (pip, pnpm install e build) na cópia de desenvolvimento: terminou com sucesso em 36 s, sem tocar no atalho da Área de Trabalho.

Testes: `tests/servidor/test_janela_de_preparo.py`.
