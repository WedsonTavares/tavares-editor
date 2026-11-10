"""Tarefa 47: o motor do mapa desenha a base da capa, o quadro de uma cena sem a legenda (o painel escreve o texto da
capa por cima). Com "--capa S01" ou os segundos do vídeo."""
import json

import pytest
from PIL import Image, ImageChops

from tests.motores.conftest import MOTOR_MAPA, rodar

pytestmark = pytest.mark.lento


def test_a_base_da_capa_e_o_quadro_sem_a_legenda(short_minimo, ambiente):
    projeto = json.loads((short_minimo / "projeto.json").read_text(encoding="utf-8"))
    assert projeto.get("legendas", True)  # o vídeo tem legenda; a capa não

    r = rodar(MOTOR_MAPA, [short_minimo, "--capa", "1.2"], ambiente)
    q = rodar(MOTOR_MAPA, [short_minimo, "--quadros", "1.2"], ambiente)

    assert r.returncode == 0 and q.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    capa = Image.open(short_minimo / "capa-base.png").convert("RGB")
    quadro = Image.open(next((short_minimo / "quadro-chave").glob("*.png"))).convert("RGB")
    assert capa.size == (1080, 1920)
    diferenca = ImageChops.difference(capa, quadro).convert("L").point(lambda v: 255 if v > 40 else 0)
    assert diferenca.crop((0, 1300, 1080, 1600)).getbbox() is not None  # a legenda não está na capa
    assert diferenca.crop((0, 0, 1080, 1250)).getbbox() is None  # e o resto é o mesmo quadro


def test_a_capa_pela_cena(short_minimo, ambiente):
    r = rodar(MOTOR_MAPA, [short_minimo, "--capa", "S01"], ambiente)

    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    assert (short_minimo / "capa-base.png").is_file()


def test_a_capa_da_cena_pega_o_momento_com_os_desenhos_e_sem_os_textos_do_video(tmp_path):
    """Tarefa 50 (10/11): a capa do vídeo 15 saiu com o mapa vazio, porque o quadro era o de 0,8 s depois do começo da
    cena, antes de os desenhos entrarem. Agora é o momento mais cheio da cena, sem título, faixa e botão de curtir (a capa
    tem o texto dela)."""
    import importlib.util

    from tests.motores.conftest import VOZ
    spec = importlib.util.spec_from_file_location("motor_mapa_capa", MOTOR_MAPA)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    proj = {"titulo": "Capa", "arquivo_saida": "c.mp4", "voz": VOZ, "cenas": [
        {"id": "S01", "texto": "Roma ergueu a cúpula com concreto, e o templo continua de pé depois de tantos séculos.",
         "camera": [12.5, 41.9, 2.4], "elementos": [
             {"tipo": "titulo", "texto": "SEM AÇO?", "em": ":roma", "y": 300},
             {"tipo": "icone", "icone": "greek-temple", "pos": [12.48, 41.89], "tam": 160, "em": ":templo"},
             {"tipo": "curtir", "em": ":cúpula", "som": False}]}]}
    pasta = tmp_path / "capa"
    pasta.mkdir()
    (pasta / "projeto.json").write_text(json.dumps(proj, ensure_ascii=False), encoding="utf-8")
    capa = m.projeto_da_capa(proj)
    video = m.Video(capa, m.Linha(capa, str(pasta), teste=True))

    t = m.instante_mais_cheio(video, "S01")

    (templo,) = [e for e in video.elems if e.s["tipo"] == "icone"]
    assert t >= templo.t0 + templo.entra  # o templo já está na tela
    assert {e.s["tipo"] for e in video.elems} == {"icone"} and capa["legendas"] is False
    assert proj["cenas"][0]["elementos"][0]["tipo"] == "titulo"  # o projeto do vídeo não muda
