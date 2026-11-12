"""12/11, pedido do Wedson depois da análise dos dois canais pela IA do YouTube ("pode aplicar isso... tudo com base em
evidências"). Os Shorts do Roma em Mapas que seguraram 64 a 70% das pessoas ("visto x deslizado") terminavam no fecho da
história, sem pergunta nem pedido falado; o do Lupa no Mapa que pedia o like no fim segurou 52,5% e teve 2,8% de curtidas
(os do Roma, de 4,7% a 9,7%).

- O Short termina no fecho, seco: sem pergunta, like, inscrição ou comentário na fala. A pergunta para os comentários vai
  na Embalagem do roteiro, fora da fala, e o pacote a usa no comentário fixado. O vídeo longo continua como era.
- A primeira fala é o título, palavra por palavra, e o título abre a curiosidade sem entregar a resposta; o pacote usa
  esse título como está.
- O Pacote lembra: publicar o título como está, com hashtag só na descrição."""
from pathlib import Path

from servidor import etapas, pacote, repeticao, seo
from tests.servidor.test_embalagem import painel
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, rodar_roteiro

ROTEIRO = ("## Embalagem\n\nTítulo: Como Roma secou um lago para plantar?\nPalavra-chave: lago Fucino\n"
           "Comentário fixado: Você plantaria no fundo de um lago?\n\n## Roteiro\n\nComo Roma secou um lago para plantar?\n\n"
           "Hoje, cenouras e batatas crescem onde aqueles navios de guerra lutaram.\n")


def test_a_pergunta_dos_comentarios_fica_na_embalagem_e_nao_conta_como_fala():
    assert seo.embalagem(ROTEIRO)["comentario_fixado"] == "Você plantaria no fundo de um lago?"
    assert [fala for _lugar, fala in repeticao.falas_do_roteiro(ROTEIRO)] == [
        "Como Roma secou um lago para plantar?", "Hoje, cenouras e batatas crescem onde aqueles navios de guerra lutaram."]


def test_o_short_termina_no_fecho_e_o_longo_continua_com_o_pedido_falado():
    short, longo = etapas.fim_do_video("vertical"), etapas.fim_do_video("horizontal")

    assert "Termine no fecho" in short and "Comentário fixado" in short
    assert "pedido falado de like e inscrição numa frase curta" not in short
    assert "pedido falado de like e inscrição numa frase curta" in longo  # o documentário longo não muda


def test_o_pedido_do_roteiro_do_short_pede_o_titulo_na_primeira_fala_e_o_fim_seco(tmp_path):
    app, claude, _ = painel(tmp_path, ["escreve"])
    with cliente_do(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))  # o canal de teste é vertical (Short)
        rodar_roteiro(c, video)
        esperar(c, video, 6, "esperando_aprovacao")

    pedido = claude.chamadas[0].texto
    assert "palavra por palavra" in pedido and "sem entregar a resposta" in pedido
    assert "Termine no fecho" in pedido and "Comentário fixado:" in pedido
    assert "pedido falado de like e inscrição numa frase curta" not in pedido


def cliente_do(app):
    from tests.servidor.apoio import cliente
    return cliente(app)


def test_o_pacote_usa_o_titulo_como_esta_e_a_pergunta_da_embalagem(tmp_path):
    (tmp_path / "roteiro.md").write_text(ROTEIRO, encoding="utf-8")

    texto = etapas.Etapas._embalagem_para_o_pacote(tmp_path / "roteiro.md")

    assert 'Título: "Como Roma secou um lago para plantar?"' in texto and "como está" in texto
    assert "Você plantaria no fundo de um lago?" in texto  # o comentário fixado vem do roteiro


def test_o_pacote_lembra_de_publicar_o_titulo_sem_hashtag(tmp_path):
    p = pacote.Pacote(titulo="Como Roma secou um lago para plantar?", descricao="O lago Fucino.\n\n#roma #historia #fucino",
                      tags=["fucino"])

    assert any("título" in lembrete.lower() and "hashtag" in lembrete.lower() for lembrete in pacote.lembretes(Path(tmp_path), p))
