"""Tarefa 68 (11/11, pedido do Wedson no vídeo 02 do Lupa no Mapa, o El Niño: "ele criou uns navios branquinhos de recorte,
mas poderia colocar uns naviozinhos legais, bem feitinhos, alinhados com o design do vídeo, inclusive as animações dos
navios se movimentando quando for o caso"). No Atlas, o ícone de barco vira um navio desenhado (caravela, cargueiro,
pesqueiro ou veleiro, do ComfyUI, no estilo das figurinhas), que vira para o lado em que anda e deixa espuma atrás.
Nos outros visuais (o Roma em Mapas), o ícone continua o mesmo."""
import importlib.util
import json

import numpy as np
import pytest

from tests.motores.conftest import MOTOR_MAPA, VOZ
from tests.motores.test_motor_desenhos import quadros, tempos

pytestmark = pytest.mark.lento
TEXTO = "Por séculos, os navios cruzaram o oceano Pacífico inteiro levando gente e mercadoria de um lado para o outro."


@pytest.fixture(scope="module")
def m():
    spec = importlib.util.spec_from_file_location("motor_navios", MOTOR_MAPA)
    motor = importlib.util.module_from_spec(spec); spec.loader.exec_module(motor)
    return motor


def test_o_icone_de_barco_vira_um_navio_e_o_resto_continua(m):
    assert m.navio_do_icone("caravel") == "caravela" and m.navio_do_icone("galleon") == "caravela"
    assert m.navio_do_icone("fishing-boat") == "pesqueiro" and m.navio_do_icone("delapouite/cargo-ship") == "cargueiro"
    assert m.navio_do_icone("sailboat") == "veleiro"
    assert all(m.navio_do_icone(n) is None for n in ("sinking-ship", "anchor", "skull-crossed-bones", "ship-wheel"))


def projeto(pasta, tema, icone):
    pasta.mkdir()
    cenas = [{"id": "S01", "texto": TEXTO, "camera": [-142.0, 0.0, 1.2], "elementos": [icone]}]
    (pasta / "projeto.json").write_text(json.dumps({"titulo": "Navios", "arquivo_saida": "n.mp4", "voz": VOZ, "fps": 30,
                                                    "palavras_por_minuto": 165, "legendas": False, "tema": tema,
                                                    "cenas": cenas}, ensure_ascii=False), encoding="utf-8")
    return pasta, tempos(cenas)


def madeira(im, caixa):
    """Onde está o casco de madeira da caravela (marrom): uma máscara booleana do recorte."""
    x = np.asarray(im.convert("RGB").crop(caixa)).astype(int)
    r, g, b = x[..., 0], x[..., 1], x[..., 2]
    return (r > 110) & (g > 55) & (g < 140) & (b < 95) & (r - g > 30)


MEIO = (330, 700, 750, 1220)


def test_no_atlas_aparece_o_navio_colorido_e_no_satelite_o_icone(tmp_path, ambiente):
    caravela = {"tipo": "icone", "icone": "caravel", "pos": [-142.0, 0.0], "tam": 160, "cor": "#ffffff", "em": "S01+0.2"}
    (atlas, t), (satelite, _) = projeto(tmp_path / "atlas", "atlas", caravela), projeto(tmp_path / "sat", "satelite", caravela)

    no_atlas, = quadros(atlas, ambiente, t["S01"][1] - 0.3)
    no_satelite, = quadros(satelite, ambiente, t["S01"][1] - 0.3)

    assert madeira(no_atlas, MEIO).sum() > 1500
    assert madeira(no_satelite, MEIO).sum() < 100


def navegando(tmp_path, ambiente, nome, de, para):
    navio = {"tipo": "icone", "icone": "caravel", "pos": [de, 0.0], "tam": 160, "em": "S01+0.2", "movimento": 0,
             "mover": {"em": "S01+0.6", "para": [para, 0.0], "dur": 3.0}}
    pasta, t = projeto(tmp_path / nome, "atlas", navio)
    no_meio, = quadros(pasta, ambiente, t["S01"][0] + 0.6 + 1.5)  # metade da viagem: o navio no centro da tela
    return no_meio


def test_o_navio_vira_para_o_lado_em_que_anda_e_deixa_espuma_atras(tmp_path, ambiente):
    oeste = navegando(tmp_path, ambiente, "oeste", -138.0, -146.0)
    leste = navegando(tmp_path, ambiente, "leste", -146.0, -138.0)

    a, b = madeira(oeste, MEIO), madeira(leste, MEIO)
    espelho = (a & b[:, ::-1]).sum() / max(1, (a | b[:, ::-1]).sum())
    igual = (a & b).sum() / max(1, (a | b).sum())
    assert espelho > 0.6 and espelho > igual + 0.15  # indo para oeste, o mesmo navio espelhado

    def espuma(im, caixa):  # a espuma é clara (o mar em volta fica abaixo de 40 nos três canais)
        x = np.asarray(im.convert("RGB").crop(caixa)).astype(int)
        return int((x.min(axis=2) > 90).sum())
    # o navio ocupa de x 450 a 650, no centro; na linha da água (y ~1000), a espuma fica a leste, de onde ele veio, e não
    # na frente (as faixas ficam fora do casco, para o contorno branco do navio não contar)
    atras_do_oeste, frente_do_oeste = espuma(oeste, (655, 985, 760, 1020)), espuma(oeste, (340, 985, 445, 1020))
    assert atras_do_oeste > 60 and atras_do_oeste > 3 * frente_do_oeste
