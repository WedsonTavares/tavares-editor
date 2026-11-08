"""O projeto que o motor não aguenta é recusado antes do render; a montagem usa a música do canal e guarda a versão."""
import copy
import re
from pathlib import Path
from typing import get_args

import pytest

from servidor import projeto_mapa
from tests.servidor.apoio import PROJETO_MAPA, ClaudeFalso, ConferenteFalso, MotorFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import esperar, etapa
from tests.servidor.test_narracao_e_montagem import ate_a_narracao, confirmar
from tests.servidor.test_quadro_chave import ate_o_quadro_chave


def com(**mudanca):
    p = copy.deepcopy(PROJETO_MAPA)
    p["cenas"][1]["elementos"].append(mudanca)
    return p


@pytest.mark.parametrize("projeto, achado", [
    (com(tipo="icone", icone="unicornio", pos=[12, 41], em=":meses"), "unicornio"),
    (com(tipo="territorio", camada="imperio_mongol"), "imperio_mongol"),
    (com(tipo="faixa", texto="X", em="S07:fim"), "S07"),
    (com(tipo="icone", icone="anchor", pos="Roma", em=":meses"), "pos"),
    (com(tipo="seta", de=[1, 2], para=[3, 4], cor="vermelho", em=":meses"), "cor"),
])
def test_projeto_que_quebraria_o_motor_e_recusado_antes_do_render(tmp_path, projeto, achado):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve", "projeto"], projeto=projeto), motores=MotorFalso())
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)

        assert achado in esperar(c, video, 7, "falhou")["mensagem"]


def test_montagem_usa_a_musica_do_canal(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve", "projeto"]), motores=MotorFalso(), conferente=ConferenteFalso())
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        musica_do_canal = Path(video["pasta"]).parents[1] / "musica"
        (musica_do_canal / "trilha.mp3").write_bytes(b"ID3 de mentira")
        confirmar(c, video)

        esperar(c, video, 9, "concluida")
        assert (Path(video["pasta"]) / "musica" / "trilha.mp3").exists()


def test_refazer_a_montagem_guarda_o_video_anterior(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve", "projeto"]), motores=MotorFalso(), conferente=ConferenteFalso())
    with cliente(app) as c:
        video = ate_a_narracao(c, tmp_path)
        confirmar(c, video)
        esperar(c, video, 10, "esperando_aprovacao")

        c.post(f"/api/etapas/{etapa(c, video, 9)['id']}/refazer")

        esperar(c, video, 9, "concluida")
        assert list((Path(video["pasta"]) / "versoes").rglob("*.mp4"))


def test_o_projeto_do_short_01_publicado_passa_como_o_motor_aceita(tmp_path):
    """Cena sem câmera continua a anterior e o zoom chega a 6,5: o Short 01 foi renderizado assim."""
    import json
    raiz = Path(__file__).resolve().parents[2]
    projeto = json.loads((raiz / "referencia" / "canal2-roma-em-mapas" / "Short 01 - Piratas" / "projeto.json").read_text(encoding="utf-8"))
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve", "projeto"], projeto=projeto), motores=MotorFalso())
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)

        esperar(c, video, 7, "esperando_aprovacao")


@pytest.mark.parametrize("mudar, achado", [
    (lambda p: p["cenas"][0].pop("camera"), "primeira cena"),
    (lambda p: p["cenas"][1].update(camera=[12.7, 41.3, 0.5]), "zoom"),
    (lambda p: p["cenas"][1].update(camera=[12.7, 41.3, 9]), "zoom"),
])
def test_camera_que_o_motor_nao_desenha_e_recusada(tmp_path, mudar, achado):
    projeto = copy.deepcopy(PROJETO_MAPA)
    mudar(projeto)
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve", "projeto"], projeto=projeto), motores=MotorFalso())
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)

        assert achado in esperar(c, video, 7, "falhou")["mensagem"]


def test_o_botao_de_like_passa_na_conferencia_do_projeto(tmp_path):
    """Tarefa 31: o "curtir" e o ícone do polegar existem para o motor."""
    projeto = com(tipo="curtir", em=":meses")
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve", "projeto"], projeto=projeto), motores=MotorFalso())
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)

        esperar(c, video, 7, "esperando_aprovacao")
    assert "thumb-up" in projeto_mapa.ICONES


def test_o_painel_e_o_motor_conhecem_os_mesmos_tipos_de_elemento():
    """Cada tipo novo do motor precisa entrar também na conferência do painel (e o contrário), senão o painel recusa
    um projeto bom ou deixa passar um que quebra o motor."""
    motor = (Path(__file__).resolve().parents[2] / "motores" / "mapa" / "mapa_shorts.py").read_text(encoding="utf-8")
    bloco = re.search(r"^TIPOS = \{(.*?)\}", motor, re.MULTILINE | re.DOTALL).group(1)
    assert set(re.findall(r"'(\w+)':", bloco)) == set(get_args(projeto_mapa.TIPOS))
