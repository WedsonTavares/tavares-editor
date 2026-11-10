"""Tarefa 44: os bonequinhos (ícones no mapa e dentro da lupa) com um movimento leve depois de entrar. Pedido do Wedson em
09/11: "tá muito paradinho, só para dar uma movimentação a mais". Sobe e desce uns pixels e inclina um pouco, cada um no
seu ritmo; "movimento": 0 deixa parado, como antes."""
import importlib.util
import json

import pytest
from PIL import Image, ImageDraw

from tests.motores.conftest import MOTOR_MAPA, VOZ

pytestmark = pytest.mark.lento


@pytest.fixture(scope="module")
def motor():
    spec = importlib.util.spec_from_file_location("motor_mapa_icones", MOTOR_MAPA)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def icones(motor, pasta, specs):
    proj = {"titulo": "Ícones", "arquivo_saida": "i.mp4", "voz": VOZ,
            "cenas": [{"id": "S01", "texto": "Os soldados marcham pela estrada até a cidade durante a noite inteira.",
                       "camera": [12.5, 41.9, 2.4], "elementos": specs}]}
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "projeto.json").write_text(json.dumps(proj, ensure_ascii=False), encoding="utf-8")
    v = motor.Video(proj, motor.Linha(proj, str(pasta), teste=True))
    return [e for e in v.elems if e.s["tipo"] == "icone"]


def caixa(motor, icone, t):
    """Onde o ícone fica desenhado no instante t, numa tela vazia (sem o mapa nem a câmera)."""
    q = Image.new("RGBA", (motor.W, motor.H), (0, 0, 0, 0))
    icone.desenhar(t, q, ImageDraw.Draw(q), None, (12.5, 41.9, 2.4))
    return q.getchannel("A").getbbox()


def test_o_icone_se_mexe_de_leve_depois_de_entrar(motor, tmp_path):
    (soldado,) = icones(motor, tmp_path / "um", [{"tipo": "icone", "icone": "person", "pos": {"x": 540, "y": 900}, "em": "S01"}])
    t = soldado.t0 + 1.0
    caixas = [caixa(motor, soldado, t + i * 0.2) for i in range(8)]

    assert len(set(caixas)) > 1  # mexe
    centro = lambda c: ((c[0] + c[2]) / 2, (c[1] + c[3]) / 2)
    x0, y0 = centro(caixas[0])
    assert all(abs(centro(c)[0] - x0) <= 6 and abs(centro(c)[1] - y0) <= 12 for c in caixas)  # de leve, no lugar


def test_movimento_zero_deixa_parado(motor, tmp_path):
    (parado,) = icones(motor, tmp_path / "parado", [{"tipo": "icone", "icone": "person", "pos": {"x": 540, "y": 900},
                                                       "em": "S01", "movimento": 0}])
    t = parado.t0 + 1.0

    assert len({caixa(motor, parado, t + i * 0.2) for i in range(8)}) == 1


def test_cada_icone_no_seu_ritmo(motor, tmp_path):
    """Dois bonequinhos lado a lado não sobem e descem juntos, como se fossem um só."""
    a, b = icones(motor, tmp_path / "dois", [
        {"tipo": "icone", "icone": "person", "pos": {"x": 340, "y": 900}, "em": "S01"},
        {"tipo": "icone", "icone": "person", "pos": {"x": 740, "y": 900}, "em": "S01"}])
    t = a.t0 + 1.0
    alturas = lambda ic: [caixa(motor, ic, t + i * 0.15)[1] for i in range(10)]

    assert alturas(a) != alturas(b)
