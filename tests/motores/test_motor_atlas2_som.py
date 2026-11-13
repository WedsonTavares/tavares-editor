"""Tarefas 91 e 92, o Atlas 2.0, passos 5 e 6 (13/11): a voz no primeiro quadro, o som mais calmo e os 60 quadros por
segundo. Na vistoria do Short de referência, a voz começa no quadro zero, a música fica uns 6 dB abaixo da voz nas pausas
(a nossa, 2,9 dB) e os efeitos são poucos (os nossos, uns 85 em 77 s); e o vídeo é 60 qps. Só no Atlas 2.0."""
import importlib.util

import numpy as np
import pytest

from tests.motores.conftest import MOTOR_MAPA, VOZ

pytestmark = pytest.mark.lento


@pytest.fixture(scope="module")
def m():
    spec = importlib.util.spec_from_file_location("motor_atlas2_som", MOTOR_MAPA)
    motor = importlib.util.module_from_spec(spec); spec.loader.exec_module(motor)
    return motor


def nomes_dos_lugares():
    return [("Sucre", -65.26, -19.03), ("La Paz", -68.15, -16.5), ("Oruro", -67.1, -17.97), ("Potosí", -65.75, -19.58),
            ("Tarija", -64.73, -21.53), ("Cobija", -68.77, -11.03), ("Trinidad", -64.9, -14.83), ("Uyuni", -66.83, -20.46)]


def projeto(tema, **extra):
    rotulos = [{"tipo": "rotulo", "texto": n, "pos": [lon, lat], "em": f"S01+{0.4 * i:.1f}", "fica": True}
               for i, (n, lon, lat) in enumerate(nomes_dos_lugares())]
    return {"titulo": "Som", "arquivo_saida": "a.mp4", "voz": VOZ, "fps": 30, "palavras_por_minuto": 165,
            "legendas": False, "tema": tema, **extra,
            "cenas": [{"id": "S01", "texto": "A Bolívia tem nove departamentos, e as cidades grandes ficam no alto dos Andes.",
                       "camera": [-65.5, -16.5, 1.6], "elementos": rotulos},
                      {"id": "S02", "texto": "E o mar ficou do outro lado da cordilheira, com o Chile.",
                       "camera": [-70.0, -22.0, 2.0], "elementos": []}]}


def video(m, tmp_path, tema, nome=None, **extra):
    p = projeto(tema, **extra)
    pasta = tmp_path / (nome or tema)
    pasta.mkdir(exist_ok=True)
    return m.Video(p, m.Linha(p, str(pasta), teste=True))


def test_a_voz_comeca_no_primeiro_quadro(m, tmp_path):
    assert video(m, tmp_path, "atlas2").L.inicio["S01"] == 0.0
    assert video(m, tmp_path, "atlas").L.inicio["S01"] == pytest.approx(0.25)  # o Atlas continua com o respiro


def test_os_cliques_ficam_espacados_no_atlas_2(m, tmp_path):
    def cliques(v):
        return [t for t, nome, *_ in m.sons_do_mapa(v) if "clique" in nome]

    antes, depois = cliques(video(m, tmp_path, "atlas")), cliques(video(m, tmp_path, "atlas2"))
    sons = sorted(t for t, *_ in m.sons_do_mapa(video(m, tmp_path, "atlas2", nome="todos")))

    assert len(antes) >= 7  # no Atlas, um clique a cada rótulo, como sempre
    assert 2 <= len(depois) <= len(antes) // 2
    for t in depois:  # cada clique que ficou está longe do som anterior
        anteriores = [s for s in sons if s < t - 1e-6]
        assert not anteriores or t - anteriores[-1] >= m.CLIQUE_A_CADA_S - 1e-6


def test_o_som_do_atlas_2_um_pouco_mais_alto_e_a_musica_volta_rapido_nas_pausas(m):
    """13/11, o Wedson ouvindo o El Niño no 2.0: "o som tá bem baixinho [...] pode aumentar um pouquinho o som quando fala,
    só um pouco, e quando não fala pode aumentar um pouco mais". A voz 1 dB acima, a música 2 dB acima e voltando em 0,2 s."""
    assert m.alvo_da_musica({"tema": "atlas2"}) == pytest.approx(m.ALVO_DA_MUSICA + 2.0)
    assert m.voz_lufs({"tema": "atlas2"}) == pytest.approx(m.VOZ_LUFS + 1.0)
    assert m.soltura_da_musica({"tema": "atlas2"}) < m.soltura_da_musica({"tema": "atlas"})
    for proj in ({"tema": "atlas"}, {"tema": "satelite"}, {}):  # os outros visuais continuam como eram
        assert (m.alvo_da_musica(proj), m.voz_lufs(proj), m.soltura_da_musica(proj)) == (-30.0, -15.0, 600)


def test_a_60_quadros_o_laco_continua_fechando(m, tmp_path):
    v = video(m, tmp_path, "atlas2", nome="laco60", laco=True, fps=60)
    ultimo, primeiro = v.quadro(v.L.total - 1 / 60), v.quadro(0.0)

    assert float(np.mean(np.abs(np.asarray(ultimo, float) - np.asarray(primeiro, float)))) < 2.0
