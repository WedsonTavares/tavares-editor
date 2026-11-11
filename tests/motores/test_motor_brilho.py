"""Tarefa 62, o brilho do Atlas (11/11). No GeoGlobeTales, a região acende com halo (o Darién verde), o X e os pontos de
perigo brilham em vermelho e a estrada tem brilho em volta. Uma opção só, "brilho" (a cor do halo), no pintar, no ícone e na
linha; com "pulsar", o halo pulsa. Os testes medem a cor do halo fora do desenho."""
import json

import pytest

from tests.motores.conftest import VOZ
from tests.motores.test_motor_desenhos import contar, quadros, tempos

pytestmark = pytest.mark.lento

VERDE = (0, 255, 102)
VERMELHO = (255, 40, 60)


def projeto(pasta, elementos):
    pasta.mkdir()
    lista = [{"id": "S01", "texto": "O Tampão de Darién é um dos lugares mais perigosos do planeta inteiro.",
              "camera": [-77.5, 8.0, 5.0], "elementos": elementos}]
    (pasta / "projeto.json").write_text(json.dumps({"titulo": "Brilho", "arquivo_saida": "b.mp4", "voz": VOZ, "fps": 30,
                                                    "palavras_por_minuto": 165, "legendas": False, "tema": "atlas",
                                                    "cenas": lista}, ensure_ascii=False), encoding="utf-8")
    return pasta, tempos(lista)


def perto(cor, alvo, tol):
    return sum((a - b) ** 2 for a, b in zip(cor, alvo)) <= tol ** 2


def halo(quadro, cor, caixa):
    """Os pixels puxados para a cor do halo (o verde ou o vermelho domina o pixel)."""
    recorte = quadro.crop(caixa).convert("RGB")
    canal = 1 if cor == VERDE else 0
    return sum(1 for p in recorte.getdata() if p[canal] > 150 and p[canal] > max(p[(canal + 1) % 3], p[(canal + 2) % 3]) + 70)


def test_o_icone_com_brilho_tem_halo_em_volta(tmp_path, ambiente):
    icone = {"tipo": "icone", "icone": "cross-mark", "pos": {"x": 540, "y": 900}, "tam": 120, "cor": "#ffffff",
             "brilho": "#ff283c", "movimento": 0}
    com, t = projeto(tmp_path / "com", [icone])
    sem, _ = projeto(tmp_path / "sem", [{k: v for k, v in icone.items() if k != "brilho"}])

    q_com, = quadros(com, ambiente, t["S01"][1] - 0.2)
    q_sem, = quadros(sem, ambiente, t["S01"][1] - 0.2)

    em_volta = (380, 740, 700, 1060)
    assert halo(q_com, VERMELHO, em_volta) > halo(q_sem, VERMELHO, em_volta) + 3000


def test_a_linha_com_brilho_tem_halo_em_volta(tmp_path, ambiente):
    linha = {"tipo": "linha", "pontos": [{"x": 100, "y": 900}, {"x": 980, "y": 900}], "cor": "#ffffff", "larg": 8, "dur": 0.3,
             "brilho": "#00ff66", "suave": False}
    com, t = projeto(tmp_path / "com", [linha])

    quadro, = quadros(com, ambiente, t["S01"][1] - 0.2)

    assert halo(quadro, VERDE, (100, 860, 980, 940)) > 4000  # o verde em volta da linha branca
