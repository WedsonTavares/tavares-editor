"""Tarefa 43: o botão do pedido de like também pede a inscrição (pedido do Wedson em 09/11: "na hora que pedir o like,
pedir para se inscrever também"). Ao lado do CURTIR entra o INSCREVA-SE, que leva um clique e vira INSCRITO, como no
YouTube. Com "inscrever": false, o botão é o de antes."""
import importlib.util
import json

import pytest
from PIL import ImageChops

from tests.motores.conftest import MOTOR_MAPA, VOZ

pytestmark = pytest.mark.lento

FALA = "Se isso já te surpreendeu, deixa o like e se inscreve, porque agora a história piora de verdade."


@pytest.fixture(scope="module")
def motor():
    spec = importlib.util.spec_from_file_location("motor_mapa_curtir", MOTOR_MAPA)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def video(motor, pasta, elementos):
    proj = {"titulo": "Curtir", "arquivo_saida": "c.mp4", "voz": VOZ, "legendas": False,
            "cenas": [{"id": "S01", "texto": FALA, "camera": [12.5, 41.9, 2.4], "elementos": elementos}]}
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "projeto.json").write_text(json.dumps(proj, ensure_ascii=False), encoding="utf-8")
    linha = motor.Linha(proj, str(pasta), teste=True)
    return motor.Video(proj, linha)


def desenhado(v, vazio, t):
    """Onde o botão está no quadro do instante t (a diferença para o mesmo quadro sem ele)."""
    return ImageChops.difference(v.quadro(t), vazio.quadro(t)).convert("L").point(lambda x: 255 if x > 30 else 0).getbbox()


def test_o_botao_pede_o_like_e_a_inscricao(motor, tmp_path):
    com = video(motor, tmp_path / "com", [{"tipo": "curtir", "em": ":like"}])
    so_like = video(motor, tmp_path / "so", [{"tipo": "curtir", "em": ":like", "inscrever": False}])
    vazio = video(motor, tmp_path / "vazio", [])
    botao = next(e for e in com.elems if e.s["tipo"] == "curtir")

    assert [som for _t, som, _v in botao.sfx] == ["pop", "tique", "pop", "tique"]  # o like e a inscrição, cada um com clique
    assert botao.t1 >= botao.t0 + 1.8  # fica até o clique da inscrição aparecer inteiro
    os_dois = desenhado(com, vazio, botao.t0 + 1.6)
    so_o_like = desenhado(so_like, vazio, botao.t0 + 1.0)
    assert os_dois and so_o_like
    assert (os_dois[2] - os_dois[0]) > (so_o_like[2] - so_o_like[0]) + 200  # o INSCREVA-SE ao lado do CURTIR
    assert os_dois[1] > 1050 and os_dois[3] < 1340  # logo acima da legenda, sem cobrir o mapa
    assert 0 <= os_dois[0] and os_dois[2] <= 1080
