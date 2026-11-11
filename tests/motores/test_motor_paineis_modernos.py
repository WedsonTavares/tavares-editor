"""Tarefa 62, os painéis modernos do Atlas (11/11). No vídeo 01 do Lupa no Mapa, o painel "A REGRA" (o esquema) saiu em papel
creme com letra antiga, no meio do visual moderno. No Atlas, os painéis (cartão, gráfico, barras, esquema, lupa, corte, a
moldura da foto) saem como no GeoGlobeTales: cartão branco, texto escuro e letra Montserrat. O satélite e o pergaminho (o Roma
em Mapas) continuam com o papel de sempre."""
import json

import pytest

from tests.motores.conftest import VOZ
from tests.motores.test_motor_desenhos import contar, quadros, tempos

pytestmark = pytest.mark.lento

CREME = (243, 233, 207)
BRANCO_DO_CARTAO = (250, 251, 253)
CARTAO = (240, 760, 840, 1160)  # o miolo do cartão, no meio da tela


def projeto(pasta, tema):
    pasta.mkdir()
    cartao = {"tipo": "cartao", "titulo": "A REGRA", "y": 960,
              "linhas": [{"icone": "caravel", "numero": 0, "rotulo": "BARCOS"}, {"icone": "person", "numero": 1, "rotulo": "PÉS"}]}
    lista = [{"id": "S01", "texto": "A regra era uma só: nada de carro, barco ou avião, só os próprios pés.",
              "camera": [-50.0, -15.0, 2.5], "elementos": [cartao]}]
    (pasta / "projeto.json").write_text(json.dumps({"titulo": "Painel", "arquivo_saida": "p.mp4", "voz": VOZ, "fps": 30,
                                                    "palavras_por_minuto": 165, "legendas": False, "tema": tema,
                                                    "cenas": lista}, ensure_ascii=False), encoding="utf-8")
    return pasta, tempos(lista)


def test_no_atlas_o_cartao_e_branco_e_sem_papel(tmp_path, ambiente):
    pasta, t = projeto(tmp_path / "atlas", "atlas")

    quadro, = quadros(pasta, ambiente, t["S01"][1] - 0.2)

    assert contar(quadro, BRANCO_DO_CARTAO, CARTAO, 8) > 60000
    assert contar(quadro, CREME, CARTAO, 8) < 500


def test_no_satelite_o_cartao_continua_de_papel(tmp_path, ambiente):
    pasta, t = projeto(tmp_path / "satelite", "satelite")

    quadro, = quadros(pasta, ambiente, t["S01"][1] - 0.2)

    assert contar(quadro, CREME, CARTAO, 8) > 60000
