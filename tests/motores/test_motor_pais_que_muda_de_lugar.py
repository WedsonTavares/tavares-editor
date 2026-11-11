"""Tarefa 62, o país que muda de lugar no tamanho real (11/11). No GeoGlobeTales, o Chile se solta e vai até a Europa para
mostrar o tamanho ("o Chile iria de Londres a Bagdá"). No Atlas, o evento "mover" do pintar leva o país até o ponto "para",
girando se pedir, no tamanho real em km no lugar novo (um grau de longitude encolhe longe do equador)."""
import importlib.util
import json
import math

import pytest

from tests.motores.conftest import MOTOR_MAPA, VOZ
from tests.motores.test_motor_desenhos import contar, quadros, tempos

pytestmark = pytest.mark.lento

MAGENTA = (255, 0, 255)


def projeto(pasta):
    pasta.mkdir()
    chile = {"tipo": "pintar", "pais": "Chile", "cor": "#ff00ff", "opacidade": 1, "rotulo": False, "fica": True,
             "eventos": [{"tipo": "mover", "em": ":brasil", "para": [-45.0, -15.0], "dur": 0.8}]}
    lista = [{"id": "S01", "texto": "Agora leve o Chile inteiro até o meio do Brasil e compare o tamanho.",
              "camera": [-58.0, -25.0, 1.0], "elementos": [chile]}]
    (pasta / "projeto.json").write_text(json.dumps({"titulo": "Tamanho", "arquivo_saida": "t.mp4", "voz": VOZ, "fps": 30,
                                                    "palavras_por_minuto": 165, "legendas": False, "tema": "atlas",
                                                    "cenas": lista}, ensure_ascii=False), encoding="utf-8")
    return pasta, tempos(lista)


def test_o_pais_sai_do_lugar_e_vai_ate_o_ponto(tmp_path, ambiente):
    pasta, t = projeto(tmp_path / "chile")
    antes, depois = quadros(pasta, ambiente, t["S01"][0] + 0.5, t["S01"][1] - 0.1)

    oeste, leste = (150, 800, 420, 1600), (650, 300, 950, 1200)  # o Chile de verdade e o meio do Brasil
    assert contar(antes, MAGENTA, oeste, 40) > 3000 and contar(antes, MAGENTA, leste, 40) < 200
    assert contar(depois, MAGENTA, oeste, 40) < 200 and contar(depois, MAGENTA, leste, 40) > 3000


def test_no_lugar_novo_o_pais_tem_o_tamanho_real_em_km():
    spec = importlib.util.spec_from_file_location("motor_mover", MOTOR_MAPA)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    largura = [[(0.0, 0.0), (10.0, 0.0), (10.0, 1.0), (0.0, 1.0)]]  # 10 graus de longitude no equador: uns 1.113 km

    no_norte = m.aneis_movidos(largura, (5.0, 0.5), (5.0, 60.5), 0.0)  # levado para 60 graus de latitude

    graus = max(x for x, _ in no_norte[0]) - min(x for x, _ in no_norte[0])
    assert graus == pytest.approx(10.0 / math.cos(math.radians(60.5)), rel=0.03)  # os mesmos km pedem o dobro de graus
