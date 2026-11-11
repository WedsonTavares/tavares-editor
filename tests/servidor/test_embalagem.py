"""Tarefa 51: a embalagem (o título e a palavra-chave) decidida antes do roteiro. Pedido do Wedson em 10/11: "o título deve
ser extremamente impactante, porque é a embalagem do vídeo"; o SEO pesa no título, na descrição com as palavras-chave, nas
hashtags e nas palavras exatas que a narração fala nos três primeiros segundos.

O que o painel achou nos vídeos 13 a 15: todos os títulos saíam "Como Roma...", o nome que as pessoas buscam (Panteão)
ficava fora do título, e a pesquisa partia do título de trabalho ("roma ergueu", "roma"), trazendo "roma street" e "roma
italia". Agora a pesquisa vem antes do roteiro, parte dos nomes da pauta junto do assunto do canal ("panteão roma"), e o
roteiro abre falando a palavra-chave do título."""
import json
from pathlib import Path

from servidor import seo
from tests.servidor.apoio import ClaudeFalso, SugestoesFalsas, cliente, montar
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, rodar_roteiro

PAUTA = """# Pauta 15: Como Roma ergueu uma cúpula de concreto sem aço?

Tema: A cúpula do Panteão e os truques de peso que a mantêm de pé há quase 1.900 anos.

## Fatos

- A cúpula do Panteão tem cerca de 43,3 m de diâmetro e continua sendo a maior de concreto sem armadura.
- O Panteão foi reconstruído no tempo de Adriano.
- A conferir antes de gravar: o ano da construção (Adriano, por volta de 126 d.C.).
"""


def test_os_nomes_da_pauta_do_mais_citado_ao_menos():
    assert seo.nomes_proprios(PAUTA)[:2] == ["Panteão", "Adriano"]
    assert "Tema" not in seo.nomes_proprios(PAUTA) and "Fatos" not in seo.nomes_proprios(PAUTA)
    assert "Via Ápia" in seo.nomes_proprios("A Via Ápia ligava Roma a Cápua. A Via Ápia tinha 560 km.")


def test_as_sementes_saem_dos_nomes_da_pauta_junto_do_assunto_do_canal():
    """"panteão" sozinho puxa Hollow Knight; "panteão roma" puxa "panteão de roma" (conferido no YouTube em 10/11)."""
    sementes = seo.sementes("Como Roma ergueu uma cúpula de concreto sem aço?", PAUTA)

    assert sementes[:4] == ["panteão", "panteão roma", "adriano", "adriano roma"]
    assert "roma ergueu" in sementes  # o título de trabalho continua entrando
    assert seo.sementes("Piratas") == ["piratas"]  # sem pauta, como antes


def test_a_semente_de_uma_palavra_so_fica_com_o_que_e_do_assunto(tmp_path):
    sugestoes = SugestoesFalsas(respostas={
        "panteão": ["panteão hollow knight", "panteão de roma", "panteão grego"],
        "panteão roma": ["panteão roma chuva", "panteão de roma um documentário"]})

    pesquisa = seo.pesquisar(tmp_path, "Como Roma ergueu uma cúpula de concreto sem aço?", sugestoes, assunto=PAUTA)

    assert pesquisa["sugestoes"]["panteão"] == ["panteão de roma"]  # o lixo de outro assunto fica de fora
    assert pesquisa["sugestoes"]["panteão roma"] == ["panteão roma chuva", "panteão de roma um documentário"]
    assert seo.ler(tmp_path)["sugestoes"] == pesquisa["sugestoes"]


def test_a_embalagem_do_roteiro_e_a_abertura():
    roteiro = ("# Roteiro\n\n## Embalagem\n\n**Título:** O segredo do Panteão\nPalavra-chave: Panteão\n\n"
               "| Cena | Narração |\n|---|---|\n| S01 | O Panteão tem 1.900 anos e nenhuma barra de aço. |\n")

    assert seo.embalagem(roteiro) == {"titulo": "O segredo do Panteão", "palavra_chave": "Panteão"}
    assert seo.abre_com("O Panteão tem 1.900 anos e nenhuma barra de aço.", "panteao")
    assert not seo.abre_com("Há quase dois mil anos, em Roma, um imperador mandou erguer o Panteão.", "Panteão")
    assert seo.abre_com("A Via Ápia tinha 560 km.", "via ápia")


ROTEIRO_COM_EMBALAGEM = ("# Roteiro\n\n## Embalagem\n\nTítulo: O segredo do Panteão\nPalavra-chave: Panteão\n\n"
                         "| Cena | Narração |\n|---|---|\n| S01 | {abertura} |\n| S02 | E está de pé até hoje. |\n")


def painel(tmp_path, cenarios, sugestoes=None):
    claude = ClaudeFalso(cenarios=cenarios)
    sugestoes = sugestoes or SugestoesFalsas()
    app, *_ = montar(tmp_path, claude=claude, sugestoes=sugestoes)
    return app, claude, sugestoes


def test_a_pesquisa_vem_antes_do_roteiro_e_o_pedido_pede_a_embalagem(tmp_path):
    app, claude, sugestoes = painel(tmp_path, ["escreve"])
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "esperando_aprovacao")

    pedido = claude.chamadas[0].texto
    assert sugestoes.chamadas == ["piratas", "roma", "historia"] and "piratas curiosidades" in pedido  # o assunto e o nicho (tarefa 57)
    assert "Palavra-chave:" in pedido and "três primeiros segundos" in pedido and "embalagem" in pedido
    assert json.loads((Path(video["pasta"]) / "seo.json").read_text(encoding="utf-8"))["versao"] == seo.VERSAO


def test_abertura_sem_a_palavra_chave_o_painel_pede_de_novo(tmp_path):
    claude = ClaudeFalso(cenarios=["roteiro_embalagem_errada", "abre_certo"])
    app, *_ = montar(tmp_path, claude=claude, sugestoes=SugestoesFalsas())
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "esperando_aprovacao")

    assert len(claude.chamadas) == 2
    assert "Panteão" in claude.chamadas[1].texto and claude.chamadas[1].sessao == "sessao-1"
    roteiro = (Path(video["pasta"]) / "roteiro.md").read_text(encoding="utf-8")
    assert "| S01 | O Panteão tem 1.900 anos" in roteiro


def test_abertura_com_a_palavra_chave_nao_pede_nada_a_mais(tmp_path):
    claude = ClaudeFalso(cenarios=["roteiro_embalagem_certa"])
    app, *_ = montar(tmp_path, claude=claude, sugestoes=SugestoesFalsas())
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "esperando_aprovacao")

    assert len(claude.chamadas) == 1


def test_o_pacote_usa_a_embalagem_e_a_pesquisa_do_roteiro(tmp_path):
    from tests.servidor.apoio import ConferenteFalso, MotorFalso
    from tests.servidor.test_pacote import ate_o_pacote
    claude = ClaudeFalso(cenarios=["roteiro_embalagem_certa", "projeto", "pacote"])
    sugestoes = SugestoesFalsas()
    app, *_ = montar(tmp_path, claude=claude, motores=MotorFalso(), conferente=ConferenteFalso(), sugestoes=sugestoes)
    with cliente(app) as c:
        video = ate_o_pacote(c, tmp_path)
        esperar(c, video, 11, "concluida")

    pedido = claude.chamadas[2].texto
    assert 'Título: "O segredo do Panteão"' in pedido and 'Palavra-chave: "Panteão"' in pedido
    assert "três hashtags" in pedido
    assert sugestoes.chamadas == ["piratas", "roma", "historia"]  # o pacote usou a pesquisa do roteiro, sem buscar de novo


def test_a_embalagem_nao_conta_como_fala():
    """Nem na conta do 1 minuto nem na conferência de repetição (o roteiro sem tabela conta os parágrafos)."""
    from servidor import repeticao
    roteiro = ("## Embalagem\n\nTítulo: O segredo do Panteão\nPalavra-chave: Panteão\n\n## Roteiro\n\n"
               "O Panteão tem 1.900 anos e nenhuma barra de aço.\n")

    assert [fala for _lugar, fala in repeticao.falas_do_roteiro(roteiro)] == ["O Panteão tem 1.900 anos e nenhuma barra de aço."]
