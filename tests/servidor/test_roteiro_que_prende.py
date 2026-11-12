"""12/11, pedido do Wedson depois do vídeo 23 do Roma em Mapas ("Como César inventou um ano de 445 dias?"): "ficou com
alguns erros no final e algumas inconsistências no roteiro. Agora o foco é 100% o roteiro: gancho, CTA, desenvolver bem,
trazer uma questão no início para prender a pessoa [...] o início, o meio e o fim, e o fechamento e a amarração"; e "cada
trecho deve ser pensado, tanto na ordem quanto na sincronia".

O vídeo 23 abriu com um título afirmativo ("Júlio César mandou um ano durar 445 dias"): o pedido mandava não repetir o
molde dos títulos recentes, que eram pergunta. Os noventa dias do conserto chegaram sem a fala dizer quanto o calendário
estava atrasado. E o fim foi um fato solto ("O nome ficou até hoje: ano bissexto"), sem responder à pergunta do começo,
numa linha sem nada para mostrar (a tela ficou parada).

- O título é pergunta (6 dos 7 do modelo do Roma; o afirmativo do Karl segurou 52,5%), e a segunda fala dá a tensão.
- Cada número da solução é preparado antes; cada linha é pensada na ordem e na sincronia (cada uma vira uma cena).
- O fecho responde à pergunta do começo, e o roteiro passa por uma releitura antes de ser entregue.
- O CTA é o botão de curtir, sem fala, agora com o som dele (o pedido falado no meio fazia gente sair, tarefa 46)."""
from servidor import etapas
from tests.servidor.test_embalagem import painel
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, rodar_roteiro
from tests.servidor.apoio import cliente


def test_o_pedido_do_roteiro_pede_pergunta_tensao_ordem_sincronia_e_amarracao(tmp_path):
    app, claude, _ = painel(tmp_path, ["escreve"])
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "esperando_aprovacao")

    pedido = " ".join(claude.chamadas[0].texto.split())
    assert "Título: uma pergunta que incomoda e que só o vídeo responde" in pedido
    assert "varie o começo da pergunta" in pedido and "Não repita a abertura nem o molde" not in pedido
    assert "a segunda, numa linha só, dá a tensão" in pedido
    assert "Todo número da solução foi preparado antes" in pedido
    assert "pensado na ordem e na sincronia" in pedido and "deixa a tela parada" in pedido
    assert "o fecho, que responde à pergunta da primeira" in pedido  # o fecho do Short amarra o vídeo
    assert "A última fala é a ponte" in pedido and "terminando em dois-pontos" in pedido  # e o laço volta ao começo
    assert "releia o roteiro como quem assiste pela primeira vez" in pedido


def test_o_cta_do_short_e_o_botao_com_som_e_nenhuma_fala_pede_like():
    short = etapas.fim_do_video("vertical")

    assert "O pedido de like é o botão na tela, com o som do clique" in short
    assert "nem no meio nem no fim" in short
