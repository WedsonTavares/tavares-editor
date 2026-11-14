"""Tarefa 99, o 3.0: os takes do vídeo longo. Pedido do Wedson (13/11): "n pode parecer junção, no fim deve ficar liso
liso". O take começa onde a câmera do take anterior parou ("camera_inicial") e viaja até a primeira cena; o take que
não é o último termina com o mapa limpo ("fim_limpo"): os elementos saem antes do fim, e o primeiro quadro do take
seguinte é o mesmo mapa. Os capítulos ("capitulos") entram na tela deitada com o título."""
import importlib.util
import math

import numpy as np
import pytest

from tests.motores.conftest import MOTOR_MAPA, VOZ

pytestmark = pytest.mark.lento

FALA_1 = "A Bolívia perdeu a costa numa guerra contra o Chile, e até hoje sonha com o mar."
FALA_2 = "Do outro lado da cordilheira, o porto de Antofagasta cresceu com o salitre e com o cobre."
FIM_DO_TAKE_1 = (-68.5, -21.5, 2.2)


@pytest.fixture(scope="module")
def m():
    spec = importlib.util.spec_from_file_location("motor_takes", MOTOR_MAPA)
    motor = importlib.util.module_from_spec(spec); spec.loader.exec_module(motor)
    return motor


def take(m, tmp_path, nome="t", **extra):
    p = {"titulo": "Take", "arquivo_saida": "t.mp4", "voz": VOZ, "fps": 30, "palavras_por_minuto": 165, "legendas": True,
         "tema": "atlas2", "formato": "deitado", **extra,
         "cenas": [{"id": "S01", "texto": FALA_1, "camera": [-64.8, -17.0, 1.4],
                    "elementos": [{"tipo": "pintar", "paises": ["Bolívia"], "cor": "#3fbf3f", "em": ":Bolívia", "fica": True},
                                  {"tipo": "etiqueta", "texto": "1879", "pos": [-66.0, -20.0], "em": ":guerra"}]},
                   {"id": "S02", "texto": FALA_2, "camera": list(FIM_DO_TAKE_1),
                    "elementos": [{"tipo": "rotulo", "texto": "Antofagasta", "pos": [-70.4, -23.6], "em": ":Antofagasta"}]}]}
    pasta = tmp_path / nome
    pasta.mkdir(exist_ok=True)
    return m.Video(p, m.Linha(p, str(pasta), teste=True))


def camera_na_tela(v, t):
    g = v.globo_em(t) if v.globos else None
    if g:
        return g[:3]
    lon, lat, z = v.camera(t)
    return lon, lat, v.mapa.raio(z)


def test_o_take_comeca_onde_o_anterior_parou_e_viaja_sem_pulo(m, tmp_path):
    v = take(m, tmp_path, camera_inicial=list(FIM_DO_TAKE_1))

    assert v.camera(0.0) == pytest.approx(FIM_DO_TAKE_1)  # o primeiro quadro é o último do take anterior
    assert v.camera(v.L.inicio["S02"] - 0.2)[:2] == pytest.approx((-64.8, -17.0))  # e chega à primeira cena
    quadros = [camera_na_tela(v, i / 30) for i in range(int(v.L.inicio["S02"] * 30))]
    anda = [math.radians(m.distancia_graus(a[:2], b[:2])) * (a[2] + b[2]) / 2 for a, b in zip(quadros, quadros[1:])]
    for i in range(1, len(anda) - 1):  # a viagem de entrada é suave: nenhum quadro destoa dos vizinhos
        assert anda[i] <= 2 * max(anda[i - 1], anda[i + 1]) + 15, (i / 30, anda[i - 1:i + 2])
    assert any("whoosh" in nome for t, nome, *_ in m.sons_do_mapa(v) if t < 0.5)  # a viagem tem o whoosh dela


def test_sem_camera_inicial_o_primeiro_quadro_e_a_primeira_cena(m, tmp_path):
    v = take(m, tmp_path, nome="sem")

    assert v.camera(0.0)[:2] == pytest.approx((-64.8, -17.0)) and 0 not in v.viagens


def test_o_take_termina_com_o_mapa_limpo(m, tmp_path):
    """O último quadro do take é o mapa sem elementos, na câmera final: o mesmo do primeiro quadro do take seguinte."""
    v = take(m, tmp_path, nome="limpo", fim_limpo=True, legendas=False)
    seguinte = take(m, tmp_path, nome="seguinte", camera_inicial=list(FIM_DO_TAKE_1), legendas=False)

    fim = np.asarray(v.quadro(v.L.total - 1 / 30).convert("RGB"), dtype=float)
    comeco = np.asarray(seguinte.quadro(0.0).convert("RGB"), dtype=float)
    assert float(np.mean(np.abs(fim - comeco))) < 1.0
    assert not [d for d, _ in v.medir(v.L.total - 1 / 30)[0] if d != "legenda"]


def test_o_titulo_do_capitulo_entra_na_tela(m, tmp_path):
    com = take(m, tmp_path, nome="cap", capitulos=[{"titulo": "A guerra do salitre", "em": "S02"}], legendas=False)
    sem = take(m, tmp_path, nome="semcap", legendas=False)
    t = com.L.inicio["S02"] + 1.0

    a = np.asarray(com.quadro(t).convert("RGB"), dtype=float)[:200, :900]
    b = np.asarray(sem.quadro(t).convert("RGB"), dtype=float)[:200, :900]
    assert float(np.mean(np.abs(a - b))) > 2.0  # no alto, à esquerda
    depois = com.L.inicio["S02"] + 6.0
    assert float(np.mean(np.abs(np.asarray(com.quadro(depois).convert("RGB"), dtype=float)[:200, :900]
                                - np.asarray(sem.quadro(depois).convert("RGB"), dtype=float)[:200, :900]))) < 0.5  # e sai
