# 104: o motor de edição com a qualidade do Material dinâmico

**O que construir:** o motor de edição (`motores/edicao/editar_material.py`) ganha campos opcionais no roteiro de edição, com o que a v3 do vídeo do Hookshot provou.

Um roteiro sem esses campos monta igual a antes. A rede de segurança prova: o mesmo roteiro, no motor de agora e no de antes (o commit tirado do Git), sai com os mesmos quadros e o mesmo som.

**Bloqueado por:** nada.

**Status:** done (14/11)

- [x] **Rede de segurança:** o roteiro do `--teste` (Vertical e Longo) monta idêntico ao motor de antes, quadro a quadro e no som.
- [x] **`fps`** (30 ou 60) e **`altura`** do vídeo longo (1080, 1440 ou 2160; o Short continua 1080x1920). O painel põe os dois (tarefa 105).
- [x] **`sons`** no trecho: o efeito sonoro no instante certo, com o volume (`{"arquivo", "em", "volume"}`).
- [x] **`textos`** no trecho: o cartão grande no ponto crucial, no alto, no meio ou embaixo, com a palavra em destaque, entrando com um pulinho.
- [x] **`emojis`** no trecho: o emoji (o caractere, pela fonte de emoji do Windows, ou um PNG da mídia comum), no lugar e no tamanho pedidos, entrando com um pulinho.
- [x] **`transicao`** na entrada do trecho: `"corte"` (o padrão), `"flash"` (o flash branco dos momentos do canal) ou `"preto"` (o fade preto da porta). A duração é sempre um número par de quadros.
- [x] **O som do apoio:** a gameplay de apoio entra com o som do jogo baixo por baixo da voz (`"som"`, de 0 a 1; o padrão é 0, mudo, como hoje).
- [x] **O foco do apoio:** o corte vertical da gameplay fica centrado onde a ação está (`"foco"`, de 0 a 1; o padrão é 0,5, como hoje).
- [x] O DINAMICO.md do motor explica os campos novos (o ROTEIRO.md fica como está, para o pedido dos outros vídeos de material não mudar).

**Como ficou (14/11):**
- a rede de segurança (`tests/motores/test_motor_edicao_controle.py`, contra o commit cffa96e) passa quadro a quadro e no som;
- os campos novos estão em `servidor/roteiro_de_edicao.py` e no motor;
- o cartão e o emoji entram com um pulinho, pelos quadros desenhados no Pillow;
- o vídeo com fundo transparente (a marca do canal) entra como apoio em tela cheia.

A referência está em `motores/edicao/DINAMICO.md`, e não no ROTEIRO.md, para o pedido dos outros vídeos de material não mudar.
