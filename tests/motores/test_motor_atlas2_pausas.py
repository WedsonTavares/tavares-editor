"""Tarefa 88, o Atlas 2.0, passo 2: as pausas (13/11). Na vistoria do Short de referência, a câmera fica parada enquanto
a informação entra, e anda entre uma revelação e outra; nos vídeos do Lupa no Mapa, metade das entradas caía com a
câmera andando (37 de 73 no Karl Bushby, 46 de 82 no El Niño), e a câmera avançava devagar a cena inteira. Só no Atlas
2.0: a viagem sai antes da cena, depois de a informação anterior ficar um pouco na tela, e chega antes da primeira
entrada da cena nova; entre as viagens, a câmera fica parada. O Atlas e os outros visuais não mudam."""
import importlib.util

import pytest

from tests.motores.conftest import MOTOR_MAPA, VOZ

pytestmark = pytest.mark.lento


@pytest.fixture(scope="module")
def m():
    spec = importlib.util.spec_from_file_location("motor_atlas2_pausas", MOTOR_MAPA)
    motor = importlib.util.module_from_spec(spec); spec.loader.exec_module(motor)
    return motor


CENAS = [
    {"id": "S01", "texto": "A Bolívia fica no meio da América do Sul, bem longe do mar.", "camera": [-64.8, -17.0, 1.2],
     "elementos": [{"tipo": "pintar", "paises": ["Bolívia"], "cor": "#3fbf3f", "em": "S01", "fica": True}]},
    {"id": "S02", "texto": "Brasília fica no Planalto Central, a mais de mil quilômetros dali.", "camera": [-47.9, -15.8, 1.4],
     "elementos": [{"tipo": "etiqueta", "texto": "1.000 km", "pos": [-47.9, -15.8], "em": ":Brasília"},
                   {"tipo": "rotulo", "texto": "Brasília", "pos": [-47.9, -15.0], "em": ":Planalto"}]},
    {"id": "S03", "texto": "Do outro lado do oceano, na Holanda, fica a corte de Haia.", "camera": [4.6, 52.1, 1.6],
     "elementos": [{"tipo": "etiqueta", "texto": "Haia", "pos": [4.3, 52.1], "em": ":Holanda"}]},
]


def video(m, tmp_path, tema):
    p = {"titulo": "Pausas", "arquivo_saida": "a.mp4", "voz": VOZ, "fps": 30, "palavras_por_minuto": 165,
         "legendas": False, "tema": tema, "cenas": [dict(c) for c in CENAS]}
    pasta = tmp_path / tema
    pasta.mkdir(exist_ok=True)
    return m.Video(p, m.Linha(p, str(pasta), teste=True))


def parada(v, t):
    """A câmera não anda entre t e t + 0,3 s (nem o globo está girando)."""
    a, b = v.camera(t), v.camera(t + 0.3)
    return v.globo_em(t) is None and all(abs(x - y) < 1e-6 for x, y in zip(a, b))


def entradas(v, *cenas):
    return [e for e in v.elems if e.cena in cenas]


def test_no_atlas_2_a_informacao_entra_com_a_camera_parada(m, tmp_path):
    v = video(m, tmp_path, "atlas2")

    for e in entradas(v, "S02", "S03"):
        assert parada(v, e.t0), (e.cena, e.s["tipo"], e.t0)


def test_no_atlas_a_camera_continua_como_era(m, tmp_path):
    """O contraste: no Atlas, a etiqueta da primeira palavra da cena entra com a câmera ainda viajando, e nada sai antes."""
    v = video(m, tmp_path, "atlas")
    etiqueta = next(e for e in entradas(v, "S02") if e.s["tipo"] == "etiqueta")

    assert not parada(v, etiqueta.t0)
    assert v.partida == {}
    assert v.empurrao == pytest.approx(0.035)


def test_a_viagem_sai_antes_da_cena_depois_de_a_informacao_ficar_na_tela(m, tmp_path):
    v = video(m, tmp_path, "atlas2")
    L = v.L

    for i, cid in ((1, "S02"), (2, "S03")):
        sai = v.partida[i]
        anterior = L.ordem[i - 1]
        ultima = max(e.t0 + e.entra for e in entradas(v, anterior))
        assert L.inicio[cid] - m.ADIANTA_S - 1e-6 <= sai < L.inicio[cid]  # sai antes, mas não muito
        assert sai >= ultima + m.SEGURA_S - 1e-6  # a informação da cena anterior ficou na tela
    assert "S03" in v.globos and v.globos["S03"]["t0"] == pytest.approx(v.partida[2])  # o globo também


def test_entre_as_viagens_a_camera_fica_parada(m, tmp_path):
    """Sem o avanço lento da câmera (o empurrão) no Atlas 2.0: chegou, ficou."""
    v, antes = video(m, tmp_path, "atlas2"), video(m, tmp_path, "atlas")
    L = v.L
    meio = L.inicio["S02"] + 1.5

    assert v.camera(meio) == pytest.approx(v.camera(v.partida[2] - 0.05))  # até a viagem seguinte sair
    assert antes.camera(meio)[2] < antes.camera(L.fim_cena("S02") - 0.7)[2]  # no Atlas, ela continua avançando


def test_o_quadro_da_viagem_adiantada_e_o_da_camera(m, tmp_path):
    """Na viagem que sai antes da cena, o quadro já mostra a câmera andando (e não o enquadramento da cena anterior)."""
    v = video(m, tmp_path, "atlas2")
    sai, chega = v.partida[1], v.L.inicio["S02"]
    t = (sai + chega) / 2

    assert v.camera(t) != pytest.approx(v.cams[0])
    assert v.camera(t) != pytest.approx(v.cams[1])
    assert v.quadro(t).size == (m.W, m.H)
