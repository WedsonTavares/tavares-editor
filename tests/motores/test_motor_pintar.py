"""Tarefa 59: o visual Atlas, com os países pintados do GeoGlobeTales (o Brasil verde, a Espanha laranja, a tinta que se
espalha). Os testes pintam de magenta, sem transparência, para contar a tinta sem confundir com o satélite."""
import json

import pytest

from tests.motores.conftest import VOZ
from tests.motores.test_motor_desenhos import contar, quadros, tempos

pytestmark = pytest.mark.lento

MAGENTA = (255, 0, 255)
LARANJA = (255, 128, 0)
POR_PALAVRA = 60 / 165


def projeto(pasta, lista, tema="atlas"):
    pasta.mkdir()
    (pasta / "projeto.json").write_text(json.dumps({"titulo": "Atlas", "arquivo_saida": "a.mp4", "voz": VOZ, "fps": 30,
                                                    "palavras_por_minuto": 165, "legendas": False, "tema": tema,
                                                    "cenas": lista}, ensure_ascii=False), encoding="utf-8")
    return pasta


def pintar(**campos):
    return {"tipo": "pintar", "cor": "#ff00ff", "opacidade": 1, "rotulo": False, "fica": True, **campos}


def test_o_brasil_se_enche_de_tinta_e_troca_de_cor_na_palavra(tmp_path, ambiente):
    lista = [{"id": "S01", "texto": "Olhe o tamanho do Brasil no mapa de hoje.", "camera": [-52.0, -12.0, 1.0],
              "elementos": [pintar(pais="Brasil", em=":brasil", entrada=0.4,
                                   eventos=[{"tipo": "cor", "em": "S02:laranja", "cor": "#ff8000", "dur": 0.3}])]},
             {"id": "S02", "texto": "Agora ele fica laranja de repente no mapa."}]
    t = tempos(lista)
    meio = (390, 810, 690, 1110)  # o miolo do Brasil, em volta do centro da tela

    antes, pintado, trocado = quadros(projeto(tmp_path / "brasil", lista), ambiente,
                                      t["S01"][0] + 0.2, t["S01"][1] - 0.1, t["S02"][1] - 0.1)

    assert contar(antes, MAGENTA, meio, 30) < 500
    assert contar(pintado, MAGENTA, meio, 30) > 80000  # 300 x 300 px quase todos de tinta
    assert contar(trocado, LARANJA, meio, 30) > 80000 and contar(trocado, MAGENTA, meio, 30) < 500


def test_o_lesoto_fica_sem_tinta_dentro_da_africa_do_sul(tmp_path, ambiente):
    lista = [{"id": "S01", "texto": "A África do Sul cerca o Lesoto por todos os lados do mapa.", "camera": [28.25, -29.55, 3.0],
              "elementos": [pintar(pais="África do Sul", entrada=0.3)]}]
    t = tempos(lista)

    quadro, = quadros(projeto(tmp_path / "lesoto", lista), ambiente, t["S01"][1] - 0.1)

    assert contar(quadro, MAGENTA, (500, 920, 580, 1000), 30) < 300  # o Lesoto, no centro da tela: sem tinta
    assert contar(quadro, MAGENTA, (200, 920, 280, 1000), 30) > 5000  # a África do Sul em volta: pintada


def test_a_tinta_se_espalha_a_partir_do_ponto_de(tmp_path, ambiente):
    lista = [{"id": "S01", "texto": "A cor se espalha pelo Brasil inteiro, do litoral até a floresta.",
              "camera": [-52.0, -12.0, 1.0],
              "elementos": [pintar(pais="Brasil", de=[-38.0, -12.0], entrada=2.4)]}]
    t = tempos(lista)
    leste, oeste = (720, 860, 820, 960), (260, 860, 360, 960)

    metade, = quadros(projeto(tmp_path / "espalha", lista), ambiente, t["S01"][0] + 1.0)

    assert contar(metade, MAGENTA, leste, 30) > 8000  # perto do litoral, já pintado
    assert contar(metade, MAGENTA, oeste, 30) < 500  # longe, a tinta ainda não chegou
