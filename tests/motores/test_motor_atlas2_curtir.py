"""Tarefa 95, o pedido de like do Atlas 2.0 (13/11). Pedido do Wedson: "o pedido de like via emoji ali tá feio, tá
estranho. Tem como modernizar e trazer uns mais bonito? E mais responsivo? Mais animados?"; dos três modelos, "eu gostei
mais do estilo 3". No Atlas 2.0, o botão fica na lateral direita, como no aplicativo: os botões redondos de curtir e de se
inscrever, com o polegar e o sino 3D (Fluent Emoji, MIT); a mãozinha 3D toca um e depois o outro, o círculo fica
vermelho com uma onda, o polegar pula com o "+1" e o sino toca. Nos outros visuais, o botão continua o de sempre."""
import importlib.util

import numpy as np
import pytest

from tests.motores.conftest import MOTOR_MAPA, VOZ

pytestmark = pytest.mark.lento

FALA = "Se isso já te surpreendeu, deixa o like e se inscreve, porque agora a história piora de verdade."


@pytest.fixture(scope="module")
def m():
    spec = importlib.util.spec_from_file_location("motor_atlas2_curtir", MOTOR_MAPA)
    motor = importlib.util.module_from_spec(spec); spec.loader.exec_module(motor)
    return motor


def video(m, tmp_path, tema, elementos, nome=None):
    p = {"titulo": "Curtir", "arquivo_saida": "c.mp4", "voz": VOZ, "fps": 30, "palavras_por_minuto": 165, "legendas": False,
         "tema": tema, "cenas": [{"id": "S01", "texto": FALA, "camera": [-64.8, -17.0, 1.2], "elementos": elementos}]}
    pasta = tmp_path / (nome or tema)
    pasta.mkdir(exist_ok=True)
    return m.Video(p, m.Linha(p, str(pasta), teste=True))


def caixa(v, t):
    return next(b for d, b in v.medir(t)[0] if d != "legenda" and d.s["tipo"] == "curtir")


def test_no_atlas_2_o_like_fica_na_lateral_e_nos_outros_no_meio(m, tmp_path):
    novo = video(m, tmp_path, "atlas2", [{"tipo": "curtir", "em": "S01+0.5"}])
    antes = video(m, tmp_path, "atlas", [{"tipo": "curtir", "em": "S01+0.5"}])
    t = novo.elems[0].t0 + 1.2

    x0, y0, x1, y1 = caixa(novo, t)
    assert x0 > 800 and y1 - y0 > 250  # os dois botões redondos, um embaixo do outro, na direita
    a0, _, a1, _ = caixa(antes, t)
    assert a0 < 540 < a1  # no Atlas, o botão de sempre, centrado


def test_o_circulo_fica_vermelho_no_toque_e_o_som_acompanha(m, tmp_path):
    v = video(m, tmp_path, "atlas2", [{"tipo": "curtir", "em": "S01+0.5"}])
    e = v.elems[0]

    def cor_do_botao(t):
        x, y = e.centro_do_botao(0)
        a = np.asarray(v.quadro(t).convert("RGB"), dtype=int)[int(y) - 50:int(y) + 50, int(x) - 50:int(x) + 50]
        vermelho = (a[..., 0] > 170) & (a[..., 1] < 90) & (a[..., 2] < 90)
        return vermelho.mean()

    assert cor_do_botao(e.t_clique - 0.15) < 0.15 < cor_do_botao(e.t_clique + 0.3)  # antes escuro, depois vermelho
    assert [som for _t, som, _v in e.sfx] == ["pop", "pop", "tique", "tique", "sino"]
    sons = m.sons_do_mapa(v)
    assert any(abs(t - e.t_clique) < 0.05 and "curtir" in nome for t, nome, *_ in sons)
    assert any(abs(t - e.t_clique_inscricao - 0.14) < 0.05 and nome == "sino" for t, nome, *_ in sons)


def test_so_o_like_sem_a_inscricao(m, tmp_path):
    v = video(m, tmp_path, "atlas2", [{"tipo": "curtir", "em": "S01+0.5", "inscrever": False}], nome="so")
    e = v.elems[0]

    x0, y0, x1, y1 = caixa(v, e.t0 + 1.0)
    assert x0 > 800 and y1 - y0 < 250  # um botão só
    assert [som for _t, som, _v in e.sfx] == ["pop", "tique"]


def test_o_like_do_2_0_usa_os_icones_3d(m):
    for nome in ("polegar", "sino", "mao"):
        im = m.icone_3d(nome, 96)
        assert im.size == (96, 96) and im.getchannel("A").getextrema()[1] == 255
