"""Tarefa 98, o 3.0: o motor do mapa deitado (1920x1080), para o vídeo longo. O projeto com "formato": "deitado" sai na
tela deitada, com a qualidade do Atlas 2.0 (o globo, as animações, o título com a voz); o meio da tela e as alturas
padrão vêm do formato, e a legenda fica perto do pé da tela. A foto de época pode ocupar a tela inteira, como metade do
vídeo longo de referência (o Capital Financeiro). Sem "formato", a tela em pé de sempre (test_motor_quadros_de_controle)."""
import importlib.util
import json

import numpy as np
import pytest
from PIL import Image

from tests.motores.conftest import MOTOR_MAPA, VOZ

pytestmark = pytest.mark.lento

FALA_1 = "Por que a Bolívia tem Marinha, se não tem mar? A resposta começa numa guerra de mil oitocentos e setenta e nove."
FALA_2 = "Antes dela, a Bolívia tinha uma costa inteira no Pacífico, com portos, minas e cidades."


@pytest.fixture(scope="module")
def m():
    spec = importlib.util.spec_from_file_location("motor_deitado", MOTOR_MAPA)
    motor = importlib.util.module_from_spec(spec); spec.loader.exec_module(motor)
    return motor


def video(m, tmp_path, elementos=(), elementos_2=(), nome="v", fotos=False):
    p = {"titulo": "Deitado", "arquivo_saida": "d.mp4", "voz": VOZ, "fps": 30, "palavras_por_minuto": 165, "legendas": True,
         "tema": "atlas2", "formato": "deitado",
         "cenas": [{"id": "S01", "texto": FALA_1, "camera": [-64.8, -17.0, 1.2], "elementos": list(elementos)},
                   {"id": "S02", "texto": FALA_2, "camera": [-68.0, -21.0, 2.0], "elementos": list(elementos_2)}]}
    pasta = tmp_path / nome
    (pasta / "fotos").mkdir(parents=True, exist_ok=True)
    if fotos:  # uma "foto de época" de teste: listras coloridas, fáceis de achar no quadro
        im = Image.new("RGB", (1200, 800))
        for i, cor in enumerate([(200, 40, 40), (40, 160, 60), (40, 60, 200), (220, 200, 40)]):
            im.paste(cor, (i * 300, 0, (i + 1) * 300, 800))
        im.save(pasta / "fotos" / "porto.jpg")
        (pasta / "fotos" / "creditos.json").write_text(json.dumps({"Porto de Antofagasta.jpg": {"arquivo": "porto.jpg"}}),
                                                       encoding="utf-8")
    return m.Video(p, m.Linha(p, str(pasta), teste=True))


def caixa(v, t, tipo):
    return next(b for d, b in v.medir(t)[0] if d != "legenda" and d.s["tipo"] == tipo)


def test_o_projeto_deitado_sai_em_1920x1080(m, tmp_path):
    v = video(m, tmp_path)

    assert v.quadro(1.0).size == (1920, 1080)
    assert (m.W, m.H, m.MEIO_X, m.TELA) == (1920, 1080, 960, (0, 0, 1920, 1080))


def test_o_titulo_no_alto_e_a_legenda_perto_do_pe(m, tmp_path):
    v = video(m, tmp_path, [{"tipo": "titulo", "texto": "1879", "em": "S01+0.5", "palavra_por_palavra": False}])
    t = v.elems[0].t0 + 1.0

    x0, y0, x1, y1 = caixa(v, t, "titulo")
    assert abs((x0 + x1) / 2 - 960) < 40 and y1 < 360  # no meio e no alto da tela deitada
    legenda = next(b for d, b in v.medir(t)[0] if d == "legenda")
    assert legenda[1] > 820 and abs((legenda[0] + legenda[2]) / 2 - 960) < 60  # a legenda perto do pé, no meio


def test_o_globo_poe_o_lugar_no_meio_da_tela_deitada(m, tmp_path):
    v = video(m, tmp_path, [{"tipo": "pintar", "paises": ["Bolívia"], "cor": "#3fbf3f", "em": "S01", "fica": True}])
    a = np.asarray(v.quadro(2.0).convert("RGB"), dtype=int)
    verde = (a[..., 1] > a[..., 0] + 40) & (a[..., 1] > a[..., 2] + 30) & (a[..., 1] > 120)
    ys, xs = np.nonzero(verde)

    assert verde.sum() > 5000
    assert abs(xs.mean() - 960) < 80 and abs(ys.mean() - 1080 * 0.5) < 120


def test_o_like_fica_na_borda_direita_da_tela_deitada(m, tmp_path):
    v = video(m, tmp_path, [{"tipo": "curtir", "em": "S01+0.5"}])
    x0, y0, x1, y1 = caixa(v, v.elems[0].t0 + 1.2, "curtir")

    assert x0 > 1650 and y1 < 1080


def test_a_foto_de_epoca_na_tela_inteira(m, tmp_path):
    v = video(m, tmp_path, elementos_2=[{"tipo": "foto", "imagem": "Porto de Antofagasta.jpg", "tela_cheia": True,
                                           "legenda": "Antofagasta, 1879", "em": "S02"}], fotos=True)
    e = v.elems[0]
    a = np.asarray(v.quadro(e.t0 + 1.0).convert("RGB"), dtype=int)

    listras = ((a[..., 0] > 170) & (a[..., 1] < 80)) | ((a[..., 2] > 170) & (a[..., 0] < 80)) | \
              ((a[..., 1] > 130) & (a[..., 0] < 80) & (a[..., 2] < 90)) | ((a[..., 0] > 190) & (a[..., 1] > 170) & (a[..., 2] < 80))
    assert listras.mean() > 0.6  # a foto cobre a tela
    entrando = np.asarray(v.quadro(e.t0 + 0.1).convert("RGB"), dtype=int)
    assert 0.05 < np.mean(np.abs(entrando - a) > 30) < 0.95  # entra dissolvendo por cima do mapa
    assert not any(d != "legenda" and d.s["tipo"] == "foto" for d, _ in v.medir(e.t0 + 1.0)[0])  # não conta como painel
