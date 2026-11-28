# 124: o Retomar de um vídeo roda só ele

**O que construir:** com um vídeo aberto, o Retomar roda só aquele vídeo (e as próximas etapas dele); os outros vídeos esperam o Retomar de cada um. O Pausar não muda.

Pedido do Wedson (27/11): "pausei o 24 porque eu iria terminar o 9. Só que quando eu vou lá no 9 e coloco em retomar, ele não vai, ele fica na fila. Ele volta para retomar o 24 [...] quero que quando eu pausar, pause, quando eu pedir para retomar, retome. Naquele que eu tô pedindo para fazer". Na escolha, sobre a etapa que roda quando se pausa: "termina e nada se perde, mas só avança a outra se eu retomar, assim nada fica rodando no automático".

**Status:** feito

## Por quê

- O Pausar era da fila inteira do perfil (tarefa 114), mesmo com o vídeo aberto, e só impede a próxima etapa de começar: a que está rodando termina. Isso ficou como está, porque é o que o Wedson escolheu.
- O Retomar soltava a fila do perfil, e ela pegava sempre o item que entrou primeiro (`ORDER BY id`), de qualquer vídeo. No dia, a narração do 9 (21:01) esperava o roteiro do 24 (20:42).

## Como funciona

- `POST /api/fila/retomar?video_id=`: o perfil é o do vídeo; grava `fila_so_video:{perfil}` em `ajuste`, e a fila (`_proximo`) só pega as etapas desse vídeo. As que ele ganhar depois (ao aprovar) também rodam.
- O Retomar sem vídeo (do perfil ou de todos) e a abertura do painel apagam a marca: tudo volta como antes.
- `GET /api/fila` devolve `so_video`. Na tela, com um vídeo aberto (e sem "Ver todos"), o botão da Fila é "Retomar este vídeo" quando ele espera e "Pausar" quando pode rodar; o aviso de etapa na fila dentro do vídeo usa o mesmo Retomar; os textos da situação dizem quando a fila roda só outro vídeo.

## Tarefas

- [x] **124a.** A fila só pega o vídeo retomado (`tests/servidor/test_fila_por_video.py`).
- [x] **124b.** A rota, o contrato e a tela.
- [x] **124c.** A suíte, o commit e o push.
