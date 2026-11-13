"""Tarefa 87, o Atlas 2.0 (13/11). Pedido do Wedson, depois da vistoria do Short de referência ("Por que os Estados Unidos
são tão poderosos?"): "o nosso, às vezes, o mapa gira, mas ele engloba uma foto [...] esse aí acontece, as animações tudo
no mapa mesmo"; "crie um novo visual, Atlas 2.0 [...] não pode se perder nada do que tem o outro".

O Atlas 2.0 é o Atlas inteiro (os mesmos elementos, as mesmas cores, a legenda, o laço) num globo só: do espaço ao close,
a mesma projeção ortográfica. O ponto do mapa vai para a tela pela projeção do globo (o que está do outro lado da Terra vai
para a borda), o enquadramento de cada cena é o mesmo do Atlas (o zoom vira o raio do globo), o que é preso no mapa
continua na tela durante a viagem, girando com o globo, e a viagem não troca de imagem."""
import importlib.util
import math

import numpy as np
import pytest

from tests.motores.conftest import MOTOR_MAPA, VOZ

pytestmark = pytest.mark.lento


@pytest.fixture(scope="module")
def m():
    spec = importlib.util.spec_from_file_location("motor_atlas2", MOTOR_MAPA)
    motor = importlib.util.module_from_spec(spec); spec.loader.exec_module(motor)
    return motor


def projeto(tema, cenas=None):
    cenas = cenas or [{"id": "S01", "texto": "A Bolívia fica no meio da América do Sul, longe do mar.",
                       "camera": [-64.8, -17.0, 1.2],
                       "elementos": [{"tipo": "pintar", "paises": ["Bolívia"], "cor": "#3fbf3f", "em": "S01", "fica": True}]}]
    return {"titulo": "Atlas 2.0", "arquivo_saida": "a.mp4", "voz": VOZ, "fps": 30, "palavras_por_minuto": 165,
            "legendas": False, "tema": tema, "cenas": cenas}


def video(m, tmp_path, tema, cenas=None):
    p = projeto(tema, cenas)
    pasta = tmp_path / tema
    pasta.mkdir(exist_ok=True)
    return m.Video(p, m.Linha(p, str(pasta), teste=True))


def verde(im):
    """O centro dos pixels pintados de verde (a Bolívia), ou None."""
    a = np.asarray(im.convert("RGB"), dtype=int)
    g = (a[..., 1] > a[..., 0] + 40) & (a[..., 1] > a[..., 2] + 30) & (a[..., 1] > 120)
    if g.sum() < 200:
        return None
    ys, xs = np.nonzero(g)
    return float(xs.mean()), float(ys.mean()), int(g.sum())


def test_o_ponto_do_mapa_vai_para_a_tela_pela_projecao_do_globo(m, tmp_path):
    v = video(m, tmp_path, "atlas2")
    cx = v.mapa.caixa((-64.8, -17.0, 1.2))

    x, y = v.mapa.para_tela(cx, -64.8, -17.0)
    assert abs(x - m.W / 2) < 1 and abs(y - cx.cys) < 1  # o centro da câmera fica no centro da tela
    assert cx.R == pytest.approx(v.raio_do_plano(-17.0, 1.2))  # o zoom do Atlas vira o raio do globo
    x, y = v.mapa.para_tela(cx, 115.2, 17.0)  # o outro lado da Terra vai para a borda do globo
    assert math.hypot(x - cx.cxs, y - cx.cys) == pytest.approx(cx.R, rel=1e-3)


def test_o_enquadramento_de_cada_cena_e_o_mesmo_do_atlas(m, tmp_path):
    """A câmera do projeto quer dizer o mesmo nos dois: a Bolívia pintada cai no mesmo lugar da tela."""
    plano, globo = video(m, tmp_path, "atlas"), video(m, tmp_path, "atlas2")

    a, b = verde(plano.quadro(2.0)), verde(globo.quadro(2.0))

    assert a and b
    assert abs(a[0] - b[0]) < 40 and abs(a[1] - b[1]) < 40  # o mesmo lugar
    assert 0.8 < b[2] / a[2] < 1.25  # e o mesmo tamanho


def cenas_com_viagem():
    return [{"id": "S01", "texto": "A Bolívia fica no meio da América do Sul, bem longe do mar.", "camera": [-64.8, -17.0, 1.2],
             "elementos": [{"tipo": "pintar", "paises": ["Bolívia"], "cor": "#3fbf3f", "em": "S01", "fica": True}]},
            {"id": "S02", "texto": "Do outro lado do oceano, na Holanda, fica a corte de Haia, onde o caso foi parar.",
             "camera": [4.6, 52.1, 1.6], "globo": {}, "elementos": []}]


def test_na_viagem_o_que_e_preso_no_mapa_gira_com_o_globo(m, tmp_path):
    """No Atlas, o que é preso no mapa espera o globo pousar (a viagem mostra a Terra sem nada). No Atlas 2.0, a Bolívia
    pintada continua na tela no começo da viagem, girando com o globo."""
    plano, globo = video(m, tmp_path, "atlas", cenas_com_viagem()), video(m, tmp_path, "atlas2", cenas_com_viagem())
    g = globo.globos["S02"]
    t = g["t0"] + g["dur"] * 0.3  # o globo já se afastou e está girando

    assert verde(globo.quadro(t)) is not None
    assert verde(plano.quadro(t)) is None


def test_a_viagem_nao_troca_de_imagem(m, tmp_path):
    """Sem a dissolução do mapa plano no globo: a mudança de um quadro para o seguinte sobe e desce aos poucos (a câmera
    andando), sem pico isolado (a imagem trocando), e a chegada na cena não muda nada."""
    v = video(m, tmp_path, "atlas2", cenas_com_viagem())
    g = v.globos["S02"]
    tempos = [g["t0"] - 0.1 + i / 15 for i in range(int((g["dur"] + 0.6) * 15))]
    quadros = [np.asarray(v.quadro(t).convert("L").resize((108, 192)), dtype=float) for t in tempos]

    saltos = [float(np.mean(np.abs(a - b))) for a, b in zip(quadros, quadros[1:])]
    for i in range(1, len(saltos) - 1):
        assert saltos[i] <= 1.8 * max(saltos[i - 1], saltos[i + 1]) + 4, (tempos[i], saltos[i - 1:i + 2])
    chegada = next(i for i, t in enumerate(tempos) if v.globo_em(t) is None and t > g["t0"])
    assert saltos[chegada - 1] < 2.0  # do globo da viagem para a cena: a mesma imagem


def test_o_laco_continua_fechando_no_primeiro_quadro(m, tmp_path):
    p = projeto("atlas2")
    p["laco"] = True
    pasta = tmp_path / "laco"; pasta.mkdir()
    v = m.Video(p, m.Linha(p, str(pasta), teste=True))
    ultimo, primeiro = v.quadro(v.L.total - 1 / 30), v.quadro(0.0)

    assert float(np.mean(np.abs(np.asarray(ultimo, float) - np.asarray(primeiro, float)))) < 2.0


def test_o_atlas_2_tem_tudo_do_atlas(m, tmp_path):
    """A letra moderna, os painéis, a legenda e os sons do Atlas valem no 2.0."""
    v = video(m, tmp_path, "atlas2")

    assert m.no_atlas(v.mapa) and "atlas2" in m.SATELITES and "atlas2" in m.ATLAS


def test_o_globo_rapido_e_o_mesmo_e_a_camera_parada_reaproveita(m, tmp_path):
    """Tarefa 92 (a 60 qps, o quadro do Atlas 2.0 levava 0,9 s): o globo pelo OpenCV é o mesmo do numpy, e a câmera
    parada não refaz o globo."""
    v = video(m, tmp_path, "atlas2")
    if m.cv2 is None:
        pytest.skip("sem o OpenCV, o globo usa o numpy")
    for cam in ((-60.0, -10.0, 0.4), (-70.0, -20.0, 4.0), (120.0, 0.0, 1.0)):
        a, _ = v.mapa._render_opencv(cam, [], [])
        b, _ = v.mapa._render_numpy(cam, [], [])
        assert float(np.mean(np.abs(np.asarray(a, float) - np.asarray(b, float)))) < 1.0, cam
    primeiro, _ = v.mapa.render((-64.8, -17.0, 1.2), [], [])
    guardado = v.mapa._ultimo
    segundo, _ = v.mapa.render((-64.8, -17.0, 1.2), [], [])
    assert v.mapa._ultimo is guardado and np.array_equal(np.asarray(primeiro), np.asarray(segundo))
    primeiro.paste((255, 0, 0), (0, 0, 50, 50))  # quem recebe pode desenhar por cima sem estragar o guardado
    assert np.asarray(v.mapa.render((-64.8, -17.0, 1.2), [], [])[0])[10, 10].tolist() != [255, 0, 0]


def camera_na_tela(v, t):
    """(lon, lat, raio do globo) do quadro t: o globo da viagem, se houver, ou a câmera das cenas."""
    g = v.globo_em(t) if v.globos else None
    if g:
        return g[:3]
    lon, lat, z = v.camera(t)
    return lon, lat, v.mapa.raio(z)


def test_a_camera_nao_pula_entre_o_globo_e_o_mapa(m, tmp_path):
    """13/11, pedido do Wedson ("um levezinho bem pequeno quando ele gira o mapa"): o projeto pede zoom 0,95; o globo da
    viagem usava 0,95 e a câmera do mapa, no mínimo 1, e o tamanho pulava 5% num quadro quando o globo começava e
    pousava. E a volta do laço saía do lugar da última cena antes de a câmera chegar lá (o mapa pulava de lugar)."""
    cenas = [{"id": "S01", "texto": "A Bolívia fica no meio da América do Sul, bem longe do mar.", "camera": [-64.8, -17.0, 0.95],
              "globo": {}, "elementos": []},
             {"id": "S02", "texto": "Brasília fica no Planalto Central, a mais de mil quilômetros dali.",
              "camera": [-47.9, -15.8, 0.95], "elementos": []},
             {"id": "S03", "texto": "Do outro lado do oceano, na Holanda, fica a corte de Haia, onde o caso foi parar.",
              "camera": [4.6, 52.1, 0.95], "globo": {}, "elementos": []},
             {"id": "S04", "texto": "E a Bolívia ainda espera a resposta, mais de cem anos depois.", "camera": [-64.8, -17.0, 1.4],
              "elementos": []}]
    p = projeto("atlas2", cenas)
    p["laco"] = True
    pasta = tmp_path / "pulos"; pasta.mkdir()
    v = m.Video(p, m.Linha(p, str(pasta), teste=True))
    assert "_volta" in v.globos

    quadros = [camera_na_tela(v, i / 60) for i in range(int(v.L.total * 60))]
    zoom = [abs(math.log(r1 / r0)) for (_, _, r0), (_, _, r1) in zip(quadros, quadros[1:])]
    anda = [math.radians(m.distancia_graus((l0, b0), (l1, b1))) * (r0 + r1) / 2
            for (l0, b0, r0), (l1, b1, r1) in zip(quadros, quadros[1:])]
    for i in range(1, len(zoom) - 1):  # o pulo é a mudança de um quadro que destoa dos vizinhos (a câmera andando, não)
        assert zoom[i] <= 2 * max(zoom[i - 1], zoom[i + 1]) + 0.01, (i / 60, zoom[i - 1:i + 2])  # o tamanho não pula
        assert anda[i] <= 2 * max(anda[i - 1], anda[i + 1]) + 15, (i / 60, anda[i - 1:i + 2])  # nem o lugar


def test_de_perto_o_satelite_aparece_por_dentro_do_pais_pintado(m, tmp_path):
    """Tarefa 94 (o modelo da Bolívia: "a pintura que some no mergulho e volta na subida"): no Atlas 2.0, no close, o
    preenchimento do país pintado some e o satélite aparece por dentro; de longe, e no Atlas, continua pintado."""
    def pintado(tema, zoom):
        cenas = [{"id": "S01", "texto": "A Bolívia fica no meio da América do Sul, bem longe do mar.",
                  "camera": [-64.8, -17.0, zoom],
                  "elementos": [{"tipo": "pintar", "paises": ["Bolívia"], "cor": "#3fbf3f", "em": "S01", "fica": True}]}]
        p = projeto(tema, cenas)
        pasta = tmp_path / f"{tema}-{zoom}"; pasta.mkdir()
        achado = verde(m.Video(p, m.Linha(p, str(pasta), teste=True)).quadro(2.0))
        return achado[2] if achado else 0

    assert pintado("atlas2", 6.0) < 0.2 * pintado("atlas", 6.0)  # de perto: o satélite por dentro
    assert pintado("atlas2", 1.2) > 0.8 * pintado("atlas", 1.2)  # de longe: pintado como sempre
    assert m.tinta_no_mergulho((0, 0, 100, 100)) == 1.0  # o mapa plano (o Atlas) não tem raio: nada some
