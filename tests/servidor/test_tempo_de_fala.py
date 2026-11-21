"""Tarefa 117b (15/11, pedido do Wedson: "não limitar essas palavras, e sim o tempo [...] como a gente pode limitar o
tempo para não passar o tempo, porém as palavras não ficar tão regrada"): o painel mede o roteiro do Atlas novo em
segundos, antes de narrar, pelas sílabas na velocidade da voz e pelas pausas do molde."""
import pytest

from servidor import tempo_de_fala

# O roteiro do Chile (vídeo 06 do Lupa, 15/11): 230 palavras e 413 sílabas; a narração montada deu 82,3 s
CHILE = """# Roteiro: Como o Chile ficou 24 vezes mais comprido que largo?

## Embalagem

Título: Como o Chile ficou 24 vezes mais comprido que largo?
Palavra-chave: Chile
Comentário fixado: Numa viagem pelo Chile, você começaria pelo Atacama ou por Magalhães?

## Roteiro

Como o Chile ficou vinte e quatro vezes mais comprido que largo?

Para o Guinness, é o país mais estreito do mundo.

Esta faixa tem quatro mil e trezentos quilômetros, quase o Brasil de norte a sul.

De largura, são cento e setenta e sete em média, e menos de cem em alguns trechos.

No século quinze, o norte era inca, e o sul, mapuche.

Em mil quinhentos e quarenta e um, os espanhóis fundaram Santiago.

Mas os mapuches resistiram, e o sul do rio Biobío continuou deles.

Quase todo o resto do continente ficou com Espanha ou Portugal.

Em mil oitocentos e dezoito, o Chile declarou a independência.

Mas, na prática, era só isto: do Atacama ao Biobío.

A leste, os Andes, a cordilheira mais comprida do mundo.

A oeste, o Pacífico.

Então, para onde crescer? Para o sul.

Em mil oitocentos e quarenta e três, o Chile ocupou o Estreito de Magalhães, no fim do continente.

Mas o norte ainda era da Bolívia e do Peru.

Em mil oitocentos e setenta e nove, estourou a Guerra do Pacífico.

O Chile venceu e levou toda a costa da Bolívia e um pedaço do Peru.

Então, como o Chile ficou tão comprido?

Sem espaço para os lados, cresceu pelas pontas.

Hoje, a Bolívia ainda tem marinha. O litoral dela virou o norte do Chile.

E quem olha esse mapa pergunta:
"""


def test_as_silabas_contam_o_tamanho_da_fala():
    assert tempo_de_fala.silabas("Chile") == 2
    assert tempo_de_fala.silabas("mil oitocentos e dezoito") == 1 + 4 + 1 + 3
    assert tempo_de_fala.silabas("Guerra do Pacífico") == 2 + 1 + 4


def test_o_roteiro_do_chile_cabe_no_tempo_que_a_narracao_deu():
    """A medida fica um pouco acima do que a narração deu (82,3 s), para o vídeo não passar do tempo."""
    segundos = tempo_de_fala.segundos_do_roteiro(CHILE)

    assert 82.3 <= segundos <= 90


def test_a_data_que_abre_a_frase_e_a_pergunta_contam_a_pausa_do_molde():
    seco = tempo_de_fala.segundos_do_roteiro("O Chile cresceu para o sul.\n\nO Chile venceu a guerra.\n")
    com_data = tempo_de_fala.segundos_do_roteiro("Em mil oitocentos e dezoito, o Chile cresceu para o sul.\n\n"
                                                 "O Chile venceu a guerra.\n")
    com_pergunta = tempo_de_fala.segundos_do_roteiro("O Chile cresceu para o sul?\n\nO Chile venceu a guerra.\n")

    # "Em mil oitocentos e dezoito,": 10 sílabas, mais a pausa da data
    from servidor.projeto_mapa import PAUSA_DEPOIS_DA_DATA, PAUSA_DEPOIS_DA_PERGUNTA
    assert com_data - seco == pytest.approx(10 * tempo_de_fala.SEGUNDOS_POR_SILABA + PAUSA_DEPOIS_DA_DATA, abs=0.01)
    assert com_pergunta - seco == pytest.approx(PAUSA_DEPOIS_DA_PERGUNTA - 0.35, abs=0.01)


def test_palavra_curta_cabe_mais_que_palavra_longa():
    """As mesmas 6 palavras: a data por extenso é curta; o nome comprido, não."""
    curta = tempo_de_fala.segundos_do_roteiro("Em mil e um, ele foi.\n")
    longa = tempo_de_fala.segundos_do_roteiro("Constantinopla, Mesopotâmia, Transcaucásia, independentemente, extraordinariamente, inconstitucional.\n")

    assert longa > curta * 2


# ----------------------------------------------------------------- o roteiro do Atlas novo, medido em tempo
def canal_no_atlas(c, tmp_path) -> dict:
    from tests.servidor.test_fila_e_roteiro import criar_canal

    canal = criar_canal(c, tmp_path)
    assert c.put(f"/api/canais/{canal['id']}/tema-do-mapa", json={"tema": "atlas2"}).status_code == 200
    assert c.put(f"/api/canais/{canal['id']}/duracao-do-short", json={"segundos": 100}).status_code == 200
    return canal


def roteiro_no_atlas(tmp_path, cenarios):
    from tests.servidor.apoio import ClaudeFalso, cliente, montar
    from tests.servidor.test_fila_e_roteiro import criar_video, esperar, rodar_roteiro

    claude = ClaudeFalso(cenarios=cenarios)
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = criar_video(c, canal_no_atlas(c, tmp_path))
        rodar_roteiro(c, video)
        parada = esperar(c, video, 6, "esperando_aprovacao")
    return claude, parada


def test_no_atlas_o_pedido_do_roteiro_fala_em_tempo_e_nao_em_palavras(tmp_path):
    claude, _ = roteiro_no_atlas(tmp_path, ["corta"])  # 120 palavras: cabe

    pedido = claude.chamadas[0].texto
    assert "medido em tempo" in pedido and "1 minuto e 40" in pedido
    assert "235 palavras" not in pedido and "até 250 palavras" not in pedido
    assert len(claude.chamadas) == 1  # coube: sem rodada de corte


def test_no_atlas_o_roteiro_que_passa_do_tempo_ganha_o_corte_em_segundos(tmp_path):
    claude, _ = roteiro_no_atlas(tmp_path, ["escreve_longo", "corta"])

    corte = claude.chamadas[1]
    assert "segundos" in corte.texto and "1 minuto e 40" in corte.texto and corte.sessao == "sessao-1"
    assert "palavras de fala" not in corte.texto
    assert "fio" in corte.texto  # cortar sem desamarrar a história


def test_no_atlas_o_roteiro_que_continua_longo_para_e_diz_o_tempo(tmp_path):
    claude, parada = roteiro_no_atlas(tmp_path, ["escreve_longo", "escreve_longo"])

    assert len(claude.chamadas) == 2  # uma rodada de corte só
    assert "segundos" in parada["mensagem"] and "1 minuto e 40" in parada["mensagem"]
