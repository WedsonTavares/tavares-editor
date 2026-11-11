"""Tarefa 65 (11/11): a câmera e a figurinha do vídeo 01 do Lupa no Mapa (Karl Bushby), refeito depois da tarefa 62. O
Wedson: "a foto não aparece na hora que menciona o nome do cara" e "em vez de só seguir o mapa de forma fluida, ele joga
para um lado, depois joga para o outro".

- A linha seguida que passa um pouco da cena (a do Chile ao Darién acabava 0,6 s depois da cena seguinte começar): o globo
  dessa cena saía de onde a câmera estava antes da linha (a Patagônia), e a câmera descia de volta e subia de novo. O zoom
  da cena (o Darién de perto) nunca acontecia.
- A linha seguida que começa enquanto o globo gira (a da Sibéria ao Irã): ela se desenhava escondida por baixo do globo,
  que pousava na Sibéria, e o vídeo pulava para o Irã.
- A figurinha presa na tela (o Karl, na abertura com o globo) esperava o globo acabar, como o que é preso ao mapa."""
import importlib.util
import json

import pytest

from tests.motores.conftest import MOTOR_MAPA, VOZ
from tests.motores.test_motor_desenhos import contar, quadros, tempos
from tests.motores.test_motor_figurinhas import AZUL, TEXTO, preparar_figurinha

pytestmark = pytest.mark.lento


@pytest.fixture(scope="module")
def m():
    spec = importlib.util.spec_from_file_location("motor_camera_do_atlas", MOTOR_MAPA)
    motor = importlib.util.module_from_spec(spec); spec.loader.exec_module(motor)
    motor.recorte_do_mundo = lambda lon0, lon1, lat0, lat1: motor.Image.new("RGB", (8, 8))  # a base não importa aqui
    return motor


def video(m, pasta, cenas):
    proj = {"titulo": "Andarilho", "arquivo_saida": "a.mp4", "voz": VOZ, "fps": 30, "palavras_por_minuto": 165,
            "legendas": False, "tema": "atlas", "cenas": cenas}
    return m.Video(proj, m.Linha(proj, str(pasta), teste=True))


def test_a_linha_que_passa_da_cena_leva_a_camera_sem_voltar_e_a_cena_seguinte_aproxima(m, tmp_path):
    rota = [[-70.9, -53.2], [-72.0, -30.0], [-78.0, -5.0], [-77.6, 8.0]]
    cenas = [{"id": "S01", "texto": "A caminhada começou no sul do Chile.", "camera": [-70.9, -50.0, 2.6],
              "elementos": [{"tipo": "linha", "pontos": rota, "cor": "#ffd84d", "em": "S01+0.3", "dur": 3.0, "fica": True,
                             "seguir": 1.4}]},
             {"id": "S02", "texto": "Chegou ao Tampão de Darién, uma selva sem estrada e com guerrilha armada.",
              "camera": [-77.7, 8.1, 3.2], "elementos": []}]
    v = video(m, tmp_path, cenas)
    linha = next(e for e in v.elems if e.s["tipo"] == "linha")
    fim_da_linha = linha.t0 + linha.dur
    assert v.L.inicio["S02"] < fim_da_linha  # a linha passa da cena, como no vídeo

    instantes = [n / 30 for n in range(8, int((fim_da_linha + 1.5) * 30))]
    assert "S02" not in v.globos and all(v.globo_em(t) is None for t in instantes)  # a rota chega ao Darién: sem globo
    # alcançada a ponta da linha (ela começa um pouco ao sul do enquadramento), a câmera só sobe; nunca volta para o sul
    latitudes = [v.camera(t)[1] for t in instantes if t >= linha.t0 + v.SEGUIR_ENTRA_S]
    assert all(b >= a - 0.05 for a, b in zip(latitudes, latitudes[1:]))
    lon, lat, zoom = v.camera(fim_da_linha + 1.2)
    assert abs(lon + 77.7) < 0.3 and abs(lat - 8.1) < 0.3 and zoom >= 3.2  # e o Darién de perto, como a cena pede


def test_a_linha_que_comeca_no_globo_espera_ele_pousar_no_comeco_dela(m, tmp_path):
    rota = [[176.0, 66.5], [150.0, 62.0], [104.3, 52.3], [71.4, 51.2], [58.4, 37.95]]
    cenas = [{"id": "S01", "texto": "A Rússia o deteve e, anos depois, proibiu a entrada dele.", "camera": [-173.0, 65.5, 2.2],
              "elementos": []},
             {"id": "S02", "texto": "Na pandemia, a viagem empacou na fronteira do Irã, por falta de visto, e ele esperou ali.",
              "camera": [160.0, 63.0, 1.3],
              "elementos": [{"tipo": "linha", "pontos": rota, "cor": "#ffd84d", "em": "S02+0.1", "dur": 1.8, "fica": True,
                             "seguir": 1.3}]}]
    v = video(m, tmp_path, cenas)
    linha = next(e for e in v.elems if e.s["tipo"] == "linha")

    g = v.globos["S02"]  # pela linha de data: no mapa plano seria o mundo inteiro, então vai pelo globo
    fim_do_globo = g["t0"] + g["dur"]
    assert g["alvo"][:2] == (176.0, 66.5)  # pousa onde a linha começa
    assert g["dur"] < 2.5  # e é curto: de verdade, são poucos graus
    assert linha.t0 == pytest.approx(fim_do_globo) and linha.sfx[0][0] == pytest.approx(linha.t0)  # a linha (e o som) depois
    lon, lat, _ = v.camera(fim_do_globo + 0.02)
    assert v.globo_em(fim_do_globo + 0.02) is None and abs(lon - 176.0) < 1.0 and abs(lat - 66.5) < 1.0
    lon, lat, _ = v.camera(linha.t0 + linha.dur + 0.1)
    assert abs(lon - 58.4) < 1.0 and abs(lat - 37.95) < 1.0  # e a câmera vai com ela até o Irã


def test_a_figurinha_presa_na_tela_aparece_por_cima_do_globo(tmp_path, ambiente):
    pasta = tmp_path / "abertura"
    pasta.mkdir()
    preparar_figurinha(pasta)
    cenas = [{"id": "S01", "texto": TEXTO, "camera": [-1.5, 53.5, 2.2], "globo": {"de": [-70.0, -40.0], "dur": 3.0},
              "elementos": [{"tipo": "figurinha", "imagem": "Andarilho.jpg", "pos": {"x": 540, "y": 1150}, "tam": 600,
                             "em": "S01+0.1", "movimento": 0}]}]
    (pasta / "projeto.json").write_text(json.dumps({"titulo": "Atlas", "arquivo_saida": "a.mp4", "voz": VOZ, "fps": 30,
                                                    "palavras_por_minuto": 165, "legendas": False, "tema": "atlas",
                                                    "cenas": cenas}, ensure_ascii=False), encoding="utf-8")

    quadro, = quadros(pasta, ambiente, tempos(cenas)["S01"][0] + 1.2)  # o globo ainda girando

    assert contar(quadro, AZUL, (440, 900, 640, 1400), 30) > 20000  # o Karl entra quando o nome é dito
