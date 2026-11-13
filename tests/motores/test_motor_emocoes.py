"""13/11, pedido do Wedson: "podemos lançar animações nos bonequinhos quando for usar, por exemplo raiva, choro, joinha,
alegria [...] é possível fazer eles ficarem assim?"; ao aprovar: "sim, mas sem exagero, o suficiente para dar emoção".

A figurinha ganha "emocao" (raiva, choro, alegria, joinha, susto ou dúvida) e "emocao_em" (a palavra). Na palavra, o motor
mexe o bonequinho de leve e põe um efeito pequeno em volta: a raiva treme e solta fumacinha, o choro solta lágrimas, a
alegria dá pulinhos com brilhos, o joinha põe a mãozinha ao lado, o susto põe o "!" e a dúvida o "?". O efeito dura pouco,
não tira o bonequinho do lugar e some sozinho. A cara da emoção vem do próprio desenho (o pedido "gerar")."""
import importlib.util

import numpy as np
import pytest

from tests.motores.conftest import MOTOR_MAPA, VOZ
from tests.motores.test_motor_figurinhas import AZUL, preparar_figurinha

pytestmark = pytest.mark.lento

TEXTO = "Inglaterra, Holanda e França reclamam muito, porque ficaram sem nada no continente inteiro"


@pytest.fixture(scope="module")
def m():
    spec = importlib.util.spec_from_file_location("motor_emocoes", MOTOR_MAPA)
    motor = importlib.util.module_from_spec(spec); spec.loader.exec_module(motor)
    motor.recorte_do_mundo = lambda lon0, lon1, lat0, lat1: motor.Image.new("RGB", (8, 8))  # a base não importa aqui
    return motor


def video(m, pasta, emocao):
    preparar_figurinha(pasta)
    figurinha = {"tipo": "figurinha", "imagem": "Andarilho.jpg", "pos": {"x": 540, "y": 1000}, "tam": 500,
                 "movimento": 0, "em": "S01"}
    if emocao:
        figurinha.update({"emocao": emocao, "emocao_em": ":reclamam"})
    proj = {"titulo": "Emoção", "arquivo_saida": "e.mp4", "voz": VOZ, "fps": 30, "palavras_por_minuto": 165,
            "legendas": False, "tema": "atlas",
            "cenas": [{"id": "S01", "texto": TEXTO, "camera": [-35.0, -30.0, 1.0], "elementos": [figurinha]}]}
    return m.Video(proj, m.Linha(proj, str(pasta), teste=True))


def cinza(im):
    return np.asarray(im.convert("L"), dtype=float)


def centro_do_bonequinho(im):
    a = np.asarray(im.convert("RGB"), dtype=int)
    azul = (np.abs(a - np.array(AZUL)).sum(axis=2) < 90)
    ys, xs = np.nonzero(azul)
    return xs.mean(), ys.mean()


@pytest.mark.parametrize("emocao", ["raiva", "choro", "alegria", "joinha", "susto", "duvida"])
def test_a_emocao_aparece_na_palavra_e_some_sozinha_sem_exagero(m, tmp_path, emocao):
    com, sem = video(m, tmp_path / "com", emocao), video(m, tmp_path / "sem", None)
    palavra = next(s for w, s, _e in com.L.palavras["S01"] if w.lower().startswith("reclamam"))

    def mudanca(t):
        return float(np.mean(np.abs(cinza(com.quadro(t)) - cinza(sem.quadro(t)))))

    antes, durante, depois = mudanca(palavra - 0.3), max(mudanca(palavra + d) for d in (0.25, 0.5, 0.8)), mudanca(palavra + 2.6)
    assert antes < 0.05  # nada antes da palavra
    assert durante > 0.15, durante  # na palavra, o efeito aparece
    assert depois < 0.05  # e some sozinho

    for d in (0.25, 0.5, 0.8):  # sem exagero: o bonequinho fica no lugar dele
        (xc, yc), (xs, ys) = centro_do_bonequinho(com.quadro(palavra + d)), centro_do_bonequinho(sem.quadro(palavra + d))
        assert abs(xc - xs) < 20 and abs(yc - ys) < 30, (emocao, d, xc - xs, yc - ys)
