"""Tarefa 47: o motor do mapa desenha a base da capa, o quadro de uma cena sem a legenda (o painel escreve o texto da
capa por cima). Com "--capa S01" ou os segundos do vídeo."""
import json

import pytest
from PIL import Image, ImageChops

from tests.motores.conftest import MOTOR_MAPA, rodar

pytestmark = pytest.mark.lento


def test_a_base_da_capa_e_o_quadro_sem_a_legenda(short_minimo, ambiente):
    projeto = json.loads((short_minimo / "projeto.json").read_text(encoding="utf-8"))
    assert projeto.get("legendas", True)  # o vídeo tem legenda; a capa não

    r = rodar(MOTOR_MAPA, [short_minimo, "--capa", "1.2"], ambiente)
    q = rodar(MOTOR_MAPA, [short_minimo, "--quadros", "1.2"], ambiente)

    assert r.returncode == 0 and q.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    capa = Image.open(short_minimo / "capa-base.png").convert("RGB")
    quadro = Image.open(next((short_minimo / "quadro-chave").glob("*.png"))).convert("RGB")
    assert capa.size == (1080, 1920)
    diferenca = ImageChops.difference(capa, quadro).convert("L").point(lambda v: 255 if v > 40 else 0)
    assert diferenca.crop((0, 1300, 1080, 1600)).getbbox() is not None  # a legenda não está na capa
    assert diferenca.crop((0, 0, 1080, 1250)).getbbox() is None  # e o resto é o mesmo quadro


def test_a_capa_pela_cena(short_minimo, ambiente):
    r = rodar(MOTOR_MAPA, [short_minimo, "--capa", "S01"], ambiente)

    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    assert (short_minimo / "capa-base.png").is_file()
