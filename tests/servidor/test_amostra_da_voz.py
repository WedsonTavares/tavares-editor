"""A amostra da voz e o texto dela no VoiceStudio (09/11, Short 03): com a amostra de até 20 s, o VoiceStudio passa o texto
do perfil ao OmniVoice como "o que a amostra fala". A palavra do texto que a amostra não fala sai no começo de cada parte
da narração e come o começo da fala."""
from servidor import amostra_da_voz


def palavras(*trios):
    return [{"palavra": p, "inicio": i, "fim": f} for p, i, f in trios]


# O perfil "IA top" de verdade: a amostra acaba em "organizada", e o transcritor que fez o texto inventou o fim da frase
# (as palavras com duração zero, no último instante da amostra).
TEXTO_IA_TOP = "Era a maior frota portuguesa jamais organizada por uma frota portuguesa."
AMOSTRA_IA_TOP = {"duracao": 17.93, "palavras": palavras(
    ("Era", 14.49, 14.96), ("a", 14.96, 15.1), ("maior", 15.1, 15.38), ("frota", 15.38, 15.92),
    ("portuguesa", 15.92, 16.7), ("jamais", 16.7, 17.18), ("organizada", 17.18, 17.9),
    ("por", 17.9, 17.9), ("uma", 17.9, 17.9), ("frota", 17.9, 17.9), ("portuguesa.", 17.9, 17.9))}


def test_o_texto_traz_palavras_que_a_amostra_nao_fala():
    assert amostra_da_voz.sobra(TEXTO_IA_TOP, AMOSTRA_IA_TOP) == ["por uma frota portuguesa."]


def test_texto_que_bate_com_a_amostra():
    texto = "Era a maior frota portuguesa jamais organizada."

    assert amostra_da_voz.sobra(texto, AMOSTRA_IA_TOP) == []


def test_trecho_que_o_transcritor_nem_chegou_a_inventar():
    amostra = {"duracao": 4.0, "palavras": palavras(("Era", 0.1, 0.4), ("a", 0.4, 0.5), ("maior", 0.5, 0.9),
                                                       ("frota.", 0.9, 1.4))}

    assert amostra_da_voz.sobra("Era a maior frota. Partiu para a Índia em março.", amostra) == [
        "Partiu para a Índia em março."]


def test_nome_ouvido_de_outro_jeito_nao_e_sobra():
    """O transcritor erra nome próprio: uma ou duas palavras diferentes não fazem a voz ler coisa a mais."""
    amostra = {"duracao": 5.0, "palavras": palavras(("Josué", 0.1, 0.6), ("orou", 0.6, 1.0), ("em", 1.0, 1.1),
                                                       ("Gibeon", 1.1, 1.7), ("e", 1.7, 1.8), ("Aialom.", 1.8, 2.5))}

    assert amostra_da_voz.sobra("Josué orou em Gibeão e Aijalom.", amostra) == []


def test_amostra_longa_o_voicestudio_nao_usa_o_texto():
    """Acima de 20 s, o VoiceStudio ignora o texto do perfil e escolhe sozinho um trecho de 15 s da amostra."""
    assert amostra_da_voz.sobra(TEXTO_IA_TOP, {**AMOSTRA_IA_TOP, "duracao": 52.1}) == []


def test_perfil_sem_texto_o_voicestudio_transcreve_sozinho():
    assert amostra_da_voz.sobra("", AMOSTRA_IA_TOP) == []
    assert amostra_da_voz.sobra("   ", AMOSTRA_IA_TOP) == []


def test_o_aviso_diz_a_voz_o_trecho_e_como_corrigir():
    aviso = amostra_da_voz.aviso("IA top", ["por uma frota portuguesa."])

    assert '"IA top"' in aviso and '"por uma frota portuguesa."' in aviso
    assert "VoiceStudio" in aviso and "texto da amostra" in aviso
