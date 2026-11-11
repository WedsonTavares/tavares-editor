"""Tarefa 53: o visual satélite do mapa. Pedido do Wedson em 10/11, com uma imagem do Brasil em satélite (contorno branco
com brilho): "quero o globo com esse nível no começo; se começar moderno, tem que ser moderno no Short todo; não esqueça
o globo animado". O mundo da NASA (Blue Marble) no globo e no mapa plano, o mundo inteiro, as fronteiras finas e o
"destaque" de um país ou estado."""
import importlib.util
import json

import pytest
from PIL import Image, ImageChops, ImageStat

from tests.motores.conftest import MOTOR_MAPA, VOZ

pytestmark = pytest.mark.lento


@pytest.fixture(scope="module")
def motor():
    spec = importlib.util.spec_from_file_location("motor_mapa_satelite", MOTOR_MAPA)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


BRASIL = [-53.0, -14.0, 1.25]


def video(motor, pasta, tema="satelite", camera=BRASIL, elementos=None, globo=None):
    cena = {"id": "S01", "texto": "O Brasil é maior do que a Europa inteira sem a Rússia, e quase ninguém sabe disso.",
            "camera": camera, "elementos": elementos or []}
    if globo is not None:
        cena["globo"] = globo
    proj = {"titulo": "Satélite", "arquivo_saida": "s.mp4", "voz": VOZ, "legendas": False, "tema": tema, "cenas": [cena]}
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "projeto.json").write_text(json.dumps(proj, ensure_ascii=False), encoding="utf-8")
    return motor.Video(proj, motor.Linha(proj, str(pasta), teste=True))


def media(im, caixa):
    return ImageStat.Stat(im.convert("RGB").crop(caixa)).mean


def test_o_mapa_de_satelite_vai_ao_brasil(motor, tmp_path):
    """O pergaminho só cobre a Europa e o Mediterrâneo; o satélite, o mundo inteiro."""
    v = video(motor, tmp_path / "br")
    q = v.quadro(1.5)

    r, g, b = media(q, (960, 1300, 1080, 1500))  # o Atlântico, a leste do Nordeste: azul
    assert b > r + 20 and b > g
    r, g, b = media(q, (300, 700, 500, 900))  # a Amazônia: verde e escura
    assert g >= b and g > 40


def test_o_zoom_quer_dizer_o_mesmo_nos_dois_visuais(motor, tmp_path):
    """O globo mergulha no mapa sem pulo: a escala do plano é a mesma no pergaminho e no satélite."""
    satelite = video(motor, tmp_path / "s", camera=[13.0, 42.0, 2.0])
    pergaminho = video(motor, tmp_path / "p", tema="pergaminho", camera=[13.0, 42.0, 2.0])

    assert satelite.raio_do_plano(42.0, 2.0) == pytest.approx(pergaminho.raio_do_plano(42.0, 2.0))
    a, b = satelite.mapa.caixa((13.0, 42.0, 2.0)), pergaminho.mapa.caixa((13.0, 42.0, 2.0))
    graus = lambda m, c: c[2] / (m.cx * m.k)  # noqa: E731 - quantos graus de longitude a tela mostra
    assert graus(satelite.mapa, a) == pytest.approx(graus(pergaminho.mapa, b), rel=0.08)


def test_as_fronteiras_finas_aparecem(motor, tmp_path):
    """A linha clara da fronteira entre o Brasil e a Bolívia, por cima da mata."""
    v = video(motor, tmp_path / "fr")
    sem = v.mapa.niveis[1]  # a base, sem as linhas
    q, caixa = v.mapa.render((-53.0, -14.0, 1.25), [], [])
    x0, y0, vw, vh = caixa
    base = sem.resize((motor.W, motor.H), Image.BILINEAR, box=(x0, y0, x0 + vw, y0 + vh))

    diferenca = ImageChops.difference(q, base).convert("L").point(lambda p: 255 if p > 40 else 0)
    assert diferenca.getbbox() is not None


def test_o_destaque_corre_em_volta_do_brasil(motor, tmp_path):
    v = video(motor, tmp_path / "d", elementos=[{"tipo": "destaque", "pais": "Brasil", "em": "S01+0.2"}])
    (destaque,) = [e for e in v.elems if e.s["tipo"] == "destaque"]
    sem = video(motor, tmp_path / "sem")
    t = destaque.t0 + destaque.entra + 0.5

    diferenca = ImageChops.difference(v.quadro(t), sem.quadro(t)).convert("L").point(lambda p: 255 if p > 30 else 0)
    assert diferenca.getbbox() is not None
    x0, y0, x1, y1 = diferenca.getbbox()
    assert x1 - x0 > 500 and y1 - y0 > 700  # o contorno do país inteiro, não um ponto
    assert v.quadro(destaque.t0 + 0.3) != v.quadro(t)  # ele corre: no começo ainda não fechou


def test_o_destaque_de_um_estado_e_de_um_pais_que_nao_existe(motor, tmp_path):
    bahia = video(motor, tmp_path / "ba", elementos=[{"tipo": "destaque", "estado": "Bahia", "pais": "Brasil"}])
    assert [e for e in bahia.elems if e.s["tipo"] == "destaque"][0].aneis

    with pytest.raises(SystemExit):
        video(motor, tmp_path / "x", elementos=[{"tipo": "destaque", "pais": "Atlântida"}])


def test_o_globo_de_satelite_fica_no_espaco(motor, tmp_path):
    """O globo animado da abertura: a Terra de satélite girando no espaço escuro, com estrelas e a atmosfera azul."""
    v = video(motor, tmp_path / "g", globo={"de": [-30, 20], "dur": 3.4})
    g = v.globos["S01"]
    q = v.quadro(g["t0"] + 0.4)
    antes, depois = v.quadro(g["t0"] + 0.4), v.quadro(g["t0"] + 1.4)

    assert sum(media(q, (0, 0, 120, 120))) < 60  # o espaço
    r, g_, b = media(q, (500, 860, 580, 940))  # o meio da Terra: o oceano ou a terra de satélite, não o pergaminho
    assert not (r > 200 and g_ > 190)
    assert antes != depois  # gira


def test_o_pergaminho_continua_igual(motor, tmp_path):
    """Sem tema (ou com "pergaminho"), o quadro é o de sempre."""
    sem_tema = video(motor, tmp_path / "a", tema=None, camera=[13.0, 42.0, 2.0])
    pergaminho = video(motor, tmp_path / "b", tema="pergaminho", camera=[13.0, 42.0, 2.0])

    assert not ImageChops.difference(sem_tema.quadro(1.0), pergaminho.quadro(1.0)).getbbox()
