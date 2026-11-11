"""Tarefa 60: a legenda e os textos do GeoGlobeTales no visual Atlas, desenhados de verdade pelo motor. O satélite (o Roma em
Mapas) continua com a legenda de sempre, com a palavra em amarelo."""
import json

import pytest

from tests.motores.conftest import VOZ
from tests.motores.test_motor_desenhos import contar, quadros, tempos

pytestmark = pytest.mark.lento

AMARELO = (255, 214, 77)        # a palavra da vez na legenda de sempre
BRANCO = (246, 246, 246)
VERMELHO = (215, 38, 61)        # a caixa da etiqueta
LEGENDA = (60, 1250, 1020, 1480)
TEXTO = "Foram vinte e sete anos andando sem parar pela estrada"


def projeto(pasta, tema, elementos):
    pasta.mkdir()
    lista = [{"id": "S01", "texto": TEXTO, "camera": [-35.0, -30.0, 1.0], "elementos": elementos}]
    (pasta / "projeto.json").write_text(json.dumps({"titulo": "Atlas", "arquivo_saida": "a.mp4", "voz": VOZ, "fps": 30,
                                                    "palavras_por_minuto": 165, "legendas": True, "tema": tema,
                                                    "cenas": lista}, ensure_ascii=False), encoding="utf-8")
    return pasta, tempos(lista)


def test_a_legenda_do_atlas_e_branca_e_a_do_satelite_tem_a_palavra_amarela(tmp_path, ambiente):
    (atlas, t), (satelite, _) = projeto(tmp_path / "atlas", "atlas", []), projeto(tmp_path / "satelite", "satelite", [])
    instante = t["S01"][0] + 2 * 60 / 165 + 0.1  # na terceira palavra

    no_atlas, = quadros(atlas, ambiente, instante)
    no_satelite, = quadros(satelite, ambiente, instante)

    assert contar(no_atlas, AMARELO, LEGENDA, 30) < 50 and contar(no_atlas, BRANCO, LEGENDA, 20) > 1500
    assert contar(no_satelite, AMARELO, LEGENDA, 30) > 1500


def test_a_etiqueta_o_alfinete_e_o_texto_na_linha_aparecem(tmp_path, ambiente):
    elementos = [{"tipo": "etiqueta", "texto": "27 anos", "complemento": "andando", "pos": {"x": 540, "y": 500}},
                 {"tipo": "rotulo", "texto": "Lima", "bandeira": "Peru", "pos": {"x": 540, "y": 1000}},
                 {"tipo": "linha", "pontos": [{"x": 200, "y": 1700}, {"x": 880, "y": 1700}], "texto": "LOOOOONGO",
                  "so_texto": True, "dur": 0.4}]
    pasta, t = projeto(tmp_path / "textos", "atlas", elementos)

    quadro, = quadros(pasta, ambiente, t["S01"][1] - 0.1)

    assert contar(quadro, VERMELHO, (340, 420, 740, 580), 30) > 2000  # a caixa vermelha da etiqueta
    assert contar(quadro, (217, 16, 35), (380, 900, 600, 990), 45) > 80  # o vermelho da bandeira do Peru, em cima do ponto
    assert contar(quadro, (255, 255, 255), (180, 1640, 900, 1760), 25) > 800  # as letras ao longo da linha
