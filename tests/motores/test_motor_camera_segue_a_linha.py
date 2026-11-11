"""A câmera que segue a linha (11/11). Pedido do Wedson no vídeo 01 do Lupa no Mapa: "o mapa muda simplesmente para outro lugar
quando deveria ir seguindo a linha; a sincronia do mapa avançando com a linha à frente". A câmera era de cena: a rota se
desenhava com a câmera parada e, na virada, ela pulava. Com "seguir" (só no Atlas), a câmera anda com a ponta da linha e,
quando ela acaba, fica no fim da rota até a próxima cena com câmera própria. A linha é magenta, para contar sem confundir com
o satélite."""
import json

import pytest

from tests.motores.conftest import VOZ
from tests.motores.test_motor_desenhos import contar, quadros, tempos

pytestmark = pytest.mark.lento

MAGENTA = (255, 0, 255)
MEIO = (440, 860, 640, 1060)  # o centro da tela
ROTA = [[-71.0, -50.0], [-72.0, -30.0], [-78.0, -5.0], [-90.0, 15.0], [-120.0, 35.0], [-150.0, 61.0]]


def projeto(pasta, seguir):
    pasta.mkdir()
    linha = {"tipo": "linha", "pontos": ROTA, "cor": "#ff00ff", "larg": 12, "dur": 3.0, "fica": True}
    if seguir:
        linha["seguir"] = True
    lista = [{"id": "S01", "texto": "Ele saiu do sul do Chile e foi andando sem parar pela costa inteira até o frio do Alasca, "
                                    "passando por desertos, selvas e montanhas, um passo depois do outro.",
              "camera": [-40.0, -20.0, 2.5], "elementos": [linha]}]  # longe da rota: o centro só tem linha se a câmera for atrás
    (pasta / "projeto.json").write_text(json.dumps({"titulo": "Rota", "arquivo_saida": "r.mp4", "voz": VOZ, "fps": 30,
                                                    "palavras_por_minuto": 165, "legendas": False, "tema": "atlas",
                                                    "cenas": lista}, ensure_ascii=False), encoding="utf-8")
    return pasta, tempos(lista)


def test_a_camera_anda_com_a_ponta_da_linha_e_fica_no_fim(tmp_path, ambiente):
    pasta, t = projeto(tmp_path / "segue", seguir=True)
    t0 = t["S01"][0]

    no_meio, no_fim = quadros(pasta, ambiente, t0 + 1.5, t0 + 4.5)

    assert contar(no_meio, MAGENTA, MEIO, 40) > 800  # a ponta da linha no centro, no meio do caminho
    assert contar(no_fim, MAGENTA, MEIO, 40) > 800   # e a câmera ficou no fim da rota (o Alasca)


def test_sem_seguir_a_camera_fica_parada_como_antes(tmp_path, ambiente):
    pasta, t = projeto(tmp_path / "parada", seguir=False)

    no_fim, = quadros(pasta, ambiente, t["S01"][0] + 4.5)

    assert contar(no_fim, MAGENTA, MEIO, 40) < 100  # a câmera continua no Brasil; a rota passa longe do centro


def test_a_viagem_do_atlas_demora_conforme_a_distancia_e_a_de_sempre_nao_muda():
    """Pedido do Wedson em 11/11: "quando for mostrar um ponto em outro lugar do mapa, deve ser mais devagar, com o globo se
    distanciando e depois se aproximando". Só no Atlas; o pergaminho e o satélite (o Roma em Mapas) continuam iguais."""
    import importlib.util
    from tests.motores.conftest import MOTOR_MAPA
    spec = importlib.util.spec_from_file_location("motor_viagem", MOTOR_MAPA)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    brasil, argentina, europa = (-50.0, -15.0, 2.5), (-64.0, -34.0, 2.5), (10.0, 50.0, 2.5)

    perto = m.viagem_da_camera(brasil, argentina, 0.9, atlas=True)
    longe = m.viagem_da_camera(brasil, europa, 0.9, atlas=True)
    de_sempre = m.viagem_da_camera(brasil, argentina, 0.9, atlas=False)

    assert perto["dur"] > 1.6 and perto["afasta"] > 1.5 and not perto["globo"]  # mais devagar, afastando no meio
    assert longe["globo"] and longe["dur"] >= 2.2  # muito longe: pelo globo, como a abertura
    assert de_sempre == {"dur": 0.9, "afasta": min(0.5, ((14 * 0.766) ** 2 + 19 ** 2) ** 0.5 / 40), "globo": False}


def test_no_atlas_a_viagem_muito_longa_vai_pelo_globo(tmp_path, ambiente):
    def projeto_de_viagem(pasta, tema):
        pasta.mkdir()
        lista = [{"id": "S01", "texto": "Tudo começou aqui no Brasil, no meio do continente.", "camera": [-50.0, -15.0, 2.5],
                  "elementos": []},
                 {"id": "S02", "texto": "E terminou do outro lado do oceano, lá na Europa, muitos anos depois.",
                  "camera": [10.0, 50.0, 2.5], "elementos": []}]
        (pasta / "projeto.json").write_text(json.dumps({"titulo": "Viagem", "arquivo_saida": "v.mp4", "voz": VOZ, "fps": 30,
                                                        "palavras_por_minuto": 165, "legendas": False, "tema": tema,
                                                        "cenas": lista}, ensure_ascii=False), encoding="utf-8")
        return pasta, tempos(lista)

    (atlas, t), (satelite, _) = projeto_de_viagem(tmp_path / "atlas", "atlas"), projeto_de_viagem(tmp_path / "sat", "satelite")
    instante = t["S02"][0] + 1.1

    no_atlas, = quadros(atlas, ambiente, instante)
    no_satelite, = quadros(satelite, ambiente, instante)

    ESPACO, BORDA = (4, 7, 16), (0, 0, 1080, 300)  # a faixa de cima: o espaço em volta do globo
    assert contar(no_atlas, ESPACO, BORDA, 10) > 150000
    assert contar(no_satelite, ESPACO, BORDA, 10) < 5000  # no satélite, a viagem continua no mapa plano
