"""Tarefa 62, as transições do Atlas (11/11). O cartão 3D: a cena começa com o mapa deitado como um cartão sobre a planta azul
e se endireita até a tela cheia, como o "Let's take a look" do GeoGlobeTales. O mergulho: quando a câmera aproxima rápido,
o quadro ganha o borrão do zoom, como a selva do Darién. A neblina já existe (luz, ambiente e escurecer)."""
import importlib.util
import json

import pytest
from PIL import Image, ImageDraw, ImageStat

from tests.motores.conftest import MOTOR_MAPA, VOZ
from tests.motores.test_motor_desenhos import contar, quadros, tempos

pytestmark = pytest.mark.lento

PLANTA = (22, 58, 107)


def projeto(pasta, tema, cartao):
    pasta.mkdir()
    cena = {"id": "S01", "texto": "Vamos dar uma olhada no mapa inteiro da América do Sul agora mesmo.",
            "camera": [-58.0, -20.0, 1.2], "elementos": []}
    if cartao:
        cena["cartao_3d"] = {"segura": 1.0, "dur": 1.0}
    (pasta / "projeto.json").write_text(json.dumps({"titulo": "Cartao", "arquivo_saida": "c.mp4", "voz": VOZ, "fps": 30,
                                                    "palavras_por_minuto": 165, "legendas": False, "tema": tema,
                                                    "cenas": [cena]}, ensure_ascii=False), encoding="utf-8")
    return pasta, tempos([cena])


def test_o_cartao_3d_virou_a_volta_pelo_globo(tmp_path, ambiente):
    """13/11, pedido do Wedson no vídeo 04 do Lupa ("às vezes ele vai trocar de mapa ou girar e vira um retângulo, como se
    fosse uma capa [...] ao invés dele, o globo continua girando como é na maioria dos takes"): a cena com "cartao_3d" não
    deita mais o mapa sobre a planta azul; ela entra pela volta no globo, até a Terra inteira, como as outras viagens."""
    pasta, t = projeto(tmp_path / "cartao", "atlas", cartao=True)

    comeco, = quadros(pasta, ambiente, t["S01"][0] + 0.3)

    assert contar(comeco, PLANTA, (0, 0, 1080, 300), 12) < 20000  # nada da planta azul do cartão


def test_no_meio_do_video_o_cartao_vira_uma_viagem_pela_terra_inteira():
    spec = importlib.util.spec_from_file_location("motor_cartao", MOTOR_MAPA)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    m.recorte_do_mundo = lambda lon0, lon1, lat0, lat1: m.Image.new("RGB", (8, 8))
    cenas = [{"id": "S01", "texto": "No Amapá, a fronteira segue o rio por muitos quilômetros.", "camera": [-51.5, 3.0, 5.0]},
             {"id": "S02", "texto": "A culpa, como sempre, é da colonização europeia do continente.",
              "camera": [-50.0, 0.0, 3.0], "cartao_3d": True}]
    proj = {"titulo": "Cartao", "arquivo_saida": "c.mp4", "voz": VOZ, "fps": 30, "palavras_por_minuto": 165,
            "legendas": False, "tema": "atlas", "cenas": cenas}
    v = m.Video(proj, m.Linha(proj, ".", teste=True))

    assert "S02" in v.globos and v.globos["S02"]["distancia"] >= m.GLOBO_LONGE  # a Terra inteira, mesmo perto
    assert all(v.inclinacao(v.L.inicio["S02"] + s) == 0.0 for s in (0.1, 0.8, 1.5))  # o mapa não deita


def test_sem_cartao_3d_e_no_satelite_nada_muda(tmp_path, ambiente):
    pasta, t = projeto(tmp_path / "sem", "atlas", cartao=False)

    quadro, = quadros(pasta, ambiente, t["S01"][0] + 0.3)

    assert contar(quadro, PLANTA, (0, 0, 1080, 300), 12) < 20000


def test_o_mergulho_borra_e_sem_forca_nao_mexe():
    spec = importlib.util.spec_from_file_location("motor_mergulho", MOTOR_MAPA)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    xadrez = Image.new("RGBA", (400, 400), (255, 255, 255, 255))
    d = ImageDraw.Draw(xadrez)
    for i in range(0, 400, 20):
        for j in range(0, 400, 20):
            if (i + j) // 20 % 2:
                d.rectangle((i, j, i + 19, j + 19), fill=(0, 0, 0, 255))
    contraste = lambda im: ImageStat.Stat(im.convert("L")).stddev[0]  # o borrão mistura o preto e o branco

    assert m.desfoque_de_zoom(xadrez, 0.0) is xadrez
    assert contraste(m.desfoque_de_zoom(xadrez, 1.0)) < contraste(xadrez) * 0.8
