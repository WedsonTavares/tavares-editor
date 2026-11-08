"""Tarefa 30: duplicações na narração (relato do Wedson em 08/11, Short 02). Três lugares onde a fala pode sair repetida:
a voz repete palavra; o Claude repete a fala entre cenas (cada cena confere com a sua, mas o vídeo diz duas vezes);
o roteiro repete um trecho."""
import copy
import json
from pathlib import Path

import pytest

from servidor.conferencia import diferencas
from servidor.repeticao import trechos_repetidos
from tests.servidor.apoio import PROJETO_MAPA, ClaudeFalso, ConferenteFalso, MotorFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, etapa, rodar_roteiro
from tests.servidor.test_narracao_e_montagem import ate_a_narracao, confirmar


@pytest.mark.parametrize("lido, repetido", [
    ("Roma passava fome fome por causa dos piratas.", "fome"),
    ("Roma passava fome por causa de de os piratas.", "de"),
    ("Roma passava fome por causa dos piratas por causa dos piratas.", "por causa dos piratas"),
])
def test_a_conferencia_acusa_palavra_ou_trecho_repetido_pela_voz(lido, repetido):
    _nota, achados = diferencas("Roma passava fome por causa dos piratas.", lido)
    assert f"repetiu '{repetido}'" in achados


def test_repeticao_que_ja_esta_no_texto_nao_e_erro():
    _nota, achados = diferencas("Muito muito longe dali.", "Muito muito longe dali.")
    assert achados == []


def test_repeticao_tripla_vira_um_aviso_so():
    _nota, achados = diferencas("Roma passava fome por causa dos piratas.", "Roma passava fome fome fome por causa dos piratas.")
    assert "repetiu 'fome'" in achados and not any(a.startswith("acrescentou") for a in achados)


def test_trecho_repetido_entre_partes_e_achado_com_o_lugar():
    partes = [("S01", "Em 67 antes de Cristo, Roma passava fome por causa dos piratas."),
              ("S02", "Roma passava fome por causa dos piratas, e Pompeu agiu rápido.")]
    roteiro = "Em 67 antes de Cristo, Roma passava fome por causa dos piratas, e Pompeu agiu rápido."
    achados = trechos_repetidos(partes, roteiro)
    assert len(achados) == 1 and "S01" in achados[0] and "S02" in achados[0] and "Roma passava fome" in achados[0]
    # o que o roteiro também diz duas vezes não é erro do Claude
    assert trechos_repetidos(partes, roteiro + " Roma passava fome por causa dos piratas.") == []


def test_frase_curta_no_fim_de_uma_cena_e_no_comeco_da_seguinte():
    """Frase de Short tem 3 a 7 palavras: a emenda repetida entre cenas vale a partir de 3."""
    partes = [("S01", "Os piratas fecharam o mar. Pompeu agiu rápido."), ("S02", "Pompeu agiu rápido. Em três meses acabou.")]
    achados = trechos_repetidos(partes, "Os piratas fecharam o mar. Pompeu agiu rápido. Em três meses acabou.")
    assert len(achados) == 1 and "S01" in achados[0] and "S02" in achados[0] and "Pompeu agiu rápido" in achados[0]


def test_grafia_diferente_da_do_roteiro_nao_vira_alarme():
    """O roteiro repete de propósito com "Cilícia"; a fala escreve "Silícia". Pelo som, é a mesma coisa."""
    roteiro = "Os piratas da Cilícia dominavam o mar inteiro. Pompeu agiu. Os piratas da Cilícia dominavam o mar inteiro."
    partes = [("S01", "Os piratas da Silícia dominavam o mar inteiro."), ("S02", "Pompeu agiu."),
              ("S03", "Os piratas da Silícia dominavam o mar inteiro.")]
    assert trechos_repetidos(partes, roteiro) == []


def test_quadro_chave_com_a_fala_repetida_entre_cenas_e_recusado(tmp_path):
    projeto = copy.deepcopy(PROJETO_MAPA)
    projeto["cenas"][0].update(texto="Roma passava fome por causa dos piratas no mar.",
                               fala="Roma passava fome por causa dos piratas no mar.")
    projeto["cenas"][1].update(texto="Roma passava fome por causa dos piratas no mar. Em 3 meses acabou.",
                               fala="Roma passava fome por causa dos piratas no mar. Em três meses acabou.")
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve", "projeto"], projeto=projeto),
                     motores=MotorFalso(), conferente=ConferenteFalso())
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        c.post(f"/api/etapas/{esperar(c, video, 6, 'esperando_aprovacao')['id']}/aprovar")
        aviso = esperar(c, video, 7, "esperando_aprovacao")
        quadros = c.get(f"/api/videos/{video['id']}/quadros").json()["quadros"]

    # um aviso na aprovação, com os quadros já desenhados: você aprova assim ou pede correção (não trava o quadro-chave)
    assert "S01" in aviso["mensagem"] and "S02" in aviso["mensagem"] and "duas vezes" in aviso["mensagem"] and len(quadros) == 3


def test_roteiro_com_trecho_repetido_chega_para_aprovacao_com_o_aviso(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve_repetido"]))
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        roteiro = esperar(c, video, 6, "esperando_aprovacao")

    assert "repete" in roteiro["mensagem"] and "Pompeu limpou o mar em três meses" in roteiro["mensagem"]  # o texto original


def test_a_voz_que_repete_palavra_vai_para_voce_ouvir(tmp_path):
    projeto = copy.deepcopy(PROJETO_MAPA)
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve", "projeto"], projeto=projeto),
                     motores=MotorFalso(leituras={"S02": "Em três três meses acabou."}), conferente=ConferenteFalso())
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        confirmar(c, video)
        esperar(c, video, 8, "esperando_aprovacao")
        parte = next(p for p in c.get(f"/api/videos/{video['id']}/narracao").json()["partes"] if p["cena"] == "S02")

    assert "repetiu 'tres'" in " ".join(parte["motivos"])


def test_depois_das_perguntas_o_aviso_do_roteiro_nao_prende_a_sessao_antiga(tmp_path):
    """Revisão da tarefa 30: o aviso do roteiro repetido vinha com a etapa ainda "voltando de perguntas"; reprovar
    depois retomava a sessão antiga com as respostas e o pedido de correção se perdia."""
    claude = ClaudeFalso(cenarios=["pergunta", "escreve_repetido", "escreve"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        parada = esperar(c, video, 6, "esperando_resposta")
        c.post(f"/api/etapas/{parada['id']}/responder", json={"aceitar_recomendacoes": True})
        aviso = esperar(c, video, 6, "esperando_aprovacao")
        c.post(f"/api/etapas/{aviso['id']}/reprovar", json={"comentario": "Tire o parágrafo repetido."})
        c.post(f"/api/etapas/{aviso['id']}/rodar")
        esperar(c, video, 6, "esperando_aprovacao")

    terceira = claude.chamadas[2]
    assert "Tire o parágrafo repetido." in terceira.texto and terceira.sessao is None


def test_roteiro_escrito_a_mao_com_paragrafo_repetido_vem_com_o_aviso(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        p = "Pompeu limpou o mar em três meses e devolveu o trigo a Roma."
        c.put(f"/api/videos/{video['id']}/roteiro", content=f"# Roteiro\n\n{p}\n\nO senado aplaudiu.\n\n{p}".encode())
        roteiro = etapa(c, video, 6)

    assert "repete" in roteiro["mensagem"]


# ------------------------------------------------------------------ segunda revisão da tarefa 30

SHORT_01 = Path(__file__).resolve().parents[2] / "referencia" / "canal2-roma-em-mapas" / "Short 01 - Piratas" / "roteiro.md"


def test_palavra_acrescentada_em_outro_ponto_nao_some_atras_da_repeticao():
    _nota, achados = diferencas("Roma passava fome por causa dos piratas.", "Roma passava fome fome por causa dos piratas e fome.")
    assert "repetiu 'fome'" in achados and "acrescentou 'fome'" in achados


def test_o_aviso_da_emenda_mostra_o_trecho_como_esta_escrito():
    partes = [("S01", "Roma tinha fome e Pompeu agiu em 67 a.C."), ("S02", "Pompeu agiu em 67 a.C. e venceu os piratas.")]
    assert trechos_repetidos(partes, "") == ['o fim de S01 se repete no começo de S02: "Pompeu agiu em 67 a.C."']


def test_o_aviso_mostra_o_trecho_repetido_mesmo_no_meio_da_secao():
    a = "Abertura longa, com muitas palavras antes. Os piratas tomaram quatrocentas cidades no Mediterrâneo. E segue."
    b = "Outra seção começa aqui. Os piratas tomaram quatrocentas cidades no Mediterrâneo. Fim."
    achados = trechos_repetidos([("01", a), ("02", b)], "")
    assert len(achados) == 1 and '"Os piratas tomaram quatrocentas cidades no Mediterrâneo."' in achados[0]


def test_o_roteiro_de_verdade_nao_da_alarme_falso():
    """As Fontes conferidas repetem os números da S10, e "O que aparece" não é fala: nada disso é a voz repetindo."""
    from servidor.repeticao import repetido_no_roteiro
    assert repetido_no_roteiro(SHORT_01.read_text(encoding="utf-8")) == []


def test_linha_repetida_na_tabela_do_roteiro_e_achada_com_a_cena():
    from servidor.repeticao import repetido_no_roteiro
    texto = SHORT_01.read_text(encoding="utf-8")
    s04 = next(linha for linha in texto.splitlines() if linha.startswith("| S04 |"))
    achados = repetido_no_roteiro(texto.replace(s04, s04 + "\n" + s04.replace("| S04 |", "| S04b |", 1), 1))
    assert len(achados) == 1 and achados[0].startswith("a linha S04b repete a linha S04:") and "O Mediterrâneo tem quase" in achados[0]


def test_trecho_repetido_no_roteiro_diz_qual_e_onde():
    from servidor.repeticao import repetido_no_roteiro
    texto = ("# Roteiro\n\nRoma passava fome. Os piratas tomaram quatrocentas cidades em todo o mar.\n\n"
             "Pompeu recebeu a missão.\n\nE no fim, os piratas tomaram quatrocentas cidades em todo o mar, lembra?")
    achados = repetido_no_roteiro(texto)
    assert len(achados) == 1
    assert "parágrafo 1" in achados[0] and "parágrafo 3" in achados[0] and "Os piratas tomaram quatrocentas cidades" in achados[0]


def test_secao_de_fontes_nao_conta_como_fala():
    from servidor.repeticao import repetido_no_roteiro
    frase = "Pompeu recebeu quinhentos navios e cento e vinte mil soldados de Roma."
    assert repetido_no_roteiro(f"# Roteiro\n\n{frase}\n\n## Fontes conferidas\n\nPlutarco: {frase}") == []


def test_paragrafo_colado_no_titulo_tambem_e_conferido():
    from servidor.repeticao import repetido_no_roteiro
    p = "Pompeu limpou o mar em três meses e devolveu o trigo a Roma."
    achados = repetido_no_roteiro(f"## Cena 1\n{p}\n\n## Cena 2\n{p}")
    assert len(achados) == 1 and "repete" in achados[0]
