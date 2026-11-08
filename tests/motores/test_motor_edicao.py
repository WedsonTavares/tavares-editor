"""Tarefa 21: testes de fumaça do motor de edição do meu material (motor 3), pela linha de comando.

O `--teste` monta com material sintético (uma gravação com tom de fala, uma foto e uma música), pela CPU, em `_teste/`."""
import json
import re
import subprocess

import pytest
from PIL import Image

from tests.motores.conftest import MOTOR_EDICAO, eventos, rodar, sondar
pytestmark = pytest.mark.lento


@pytest.fixture
def pasta(tmp_path):
    p = tmp_path / "01 - Minha viagem"
    p.mkdir()
    return p


def test_teste_vertical_monta_o_video_com_audio_e_a_timeline_do_premiere(pasta, ambiente):
    r = rodar(MOTOR_EDICAO, [pasta, "--teste", "--progresso-json"], ambiente)

    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    ev = eventos(r.stdout)
    assert ev[-1]["fase"] == "pronto"
    trechos = [e for e in ev if e["fase"] == "trechos"]
    assert trechos[-1]["feito"] == trechos[-1]["total"] == 3
    video = pasta / "_teste" / "teste_edicao.mp4"
    largura, altura, duracao = sondar(video, ambiente)
    assert (largura, altura) == (1080, 1920) and abs(duracao - 6.5) < 0.4  # 2,5 + 2,5 + 1,5 s
    info = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(video)], env=ambiente, capture_output=True, text=True).stderr
    assert "Audio:" in info
    timeline = (pasta / "_teste" / "timeline_premiere.xml").read_text(encoding="utf-8")
    assert "fala.mp4" in timeline and "<in>" in timeline and "trilha.wav" in timeline
    assert not (pasta / "teste_edicao.mp4").exists()  # o teste não toca nos arquivos de verdade


def test_teste_longo_rapido_sai_deitado(pasta, ambiente):
    r = rodar(MOTOR_EDICAO, [pasta, "--teste", "--formato", "longo", "--rapido"], ambiente)

    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    largura, altura, _ = sondar(pasta / "_teste" / "teste_edicao_rapido.mp4", ambiente)  # a prévia leve leva _rapido no nome
    assert (largura, altura) == (960, 540)


def test_rodar_de_novo_aproveita_os_trechos_prontos(pasta, ambiente):
    rodar(MOTOR_EDICAO, [pasta, "--teste", "--rapido"], ambiente)

    r = rodar(MOTOR_EDICAO, [pasta, "--teste", "--rapido", "--progresso-json"], ambiente)

    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    primeiro = next(e for e in eventos(r.stdout) if e["fase"] == "trechos")
    assert primeiro["retomado"] is True and primeiro["feito"] == primeiro["total"]


def test_quadros_desenha_so_os_instantes_pedidos(pasta, ambiente):
    r = rodar(MOTOR_EDICAO, [pasta, "--teste", "--quadros", "1,50%,fim"], ambiente)

    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    pngs = sorted((pasta / "_teste" / "quadro-chave").glob("*.png"))
    assert len(pngs) == 3 and all(Image.open(p).size == (1080, 1920) for p in pngs)
    assert not (pasta / "_teste" / "teste_edicao.mp4").exists()


def test_roteiro_de_verdade_com_o_material_da_pasta(pasta, ambiente):
    """Fora do teste: lê roteiro-de-edicao.json e material/ da pasta e grava o vídeo nela, pela CPU."""
    gravacoes, fotos = pasta / "material" / "gravacoes", pasta / "material" / "fotos"
    gravacoes.mkdir(parents=True)
    fotos.mkdir(parents=True)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=1280x720:d=4",
                    "-f", "lavfi", "-i", "sine=f=200:d=4", "-c:v", "libx264", "-c:a", "aac", "-shortest",
                    str(gravacoes / "camera.mp4")], env=ambiente, check=True)
    Image.new("RGB", (800, 600), "navy").save(fotos / "mapa.jpg")
    (pasta / "roteiro-de-edicao.json").write_text(json.dumps({
        "titulo": "Minha viagem", "formato": "longo", "arquivo_saida": "01_Minha_viagem.mp4",
        "trechos": [{"id": "T01", "arquivo": "gravacoes/camera.mp4", "inicio": 0.5, "fim": 3.0,
                     "apoio": [{"arquivo": "fotos/mapa.jpg", "em": 0.5, "dur": 1.0, "layout": "tela-cheia"}]},
                    {"id": "T02", "arquivo": "fotos/mapa.jpg", "dur": 1.0}]}), encoding="utf-8")

    r = rodar(MOTOR_EDICAO, [pasta, "--cpu", "--rapido"], ambiente)

    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    largura, altura, duracao = sondar(pasta / "01_Minha_viagem_rapido.mp4", ambiente)
    assert (largura, altura) == (960, 540) and abs(duracao - 3.5) < 0.4


def test_roteiro_errado_para_com_o_motivo_em_portugues(pasta, ambiente):
    (pasta / "material" / "gravacoes").mkdir(parents=True)
    (pasta / "roteiro-de-edicao.json").write_text(json.dumps({
        "titulo": "X", "formato": "vertical",
        "trechos": [{"id": "T01", "arquivo": "gravacoes/sumiu.mp4", "inicio": 2, "fim": 1}]}), encoding="utf-8")

    r = rodar(MOTOR_EDICAO, [pasta, "--progresso-json"], ambiente)

    assert r.returncode != 0
    erro = eventos(r.stdout)[-1]
    assert erro["fase"] == "erro" and "T01" in erro["mensagem"] and re.search(r"[áéíóúãç]|fim|início", erro["mensagem"])


def _rosto(img, cx, cy, s=2.2):
    """Um rosto desenhado que o detector do OpenCV reconhece (o material sintético não tem rosto)."""
    import cv2
    cv2.ellipse(img, (cx, cy), (int(70 * s), int(95 * s)), 0, 0, 360, (150, 180, 220), -1)
    for dx in (-28, 28):
        cv2.ellipse(img, (cx + int(dx * s), cy - int(20 * s)), (int(14 * s), int(7 * s)), 0, 0, 360, (40, 40, 40), -1)
        cv2.line(img, (cx + int((dx - 16) * s), cy - int(38 * s)), (cx + int((dx + 16) * s), cy - int(40 * s)), (30, 30, 30), 11)
    cv2.line(img, (cx, cy - int(5 * s)), (cx - int(6 * s), cy + int(25 * s)), (110, 130, 170), 9)
    cv2.ellipse(img, (cx, cy + int(48 * s)), (int(26 * s), int(9 * s)), 0, 0, 360, (60, 60, 140), -1)


def test_no_vertical_o_corte_segue_o_rosto(pasta, ambiente):
    cv2 = pytest.importorskip("cv2")
    import numpy as np
    gravacoes = pasta / "material" / "gravacoes"
    gravacoes.mkdir(parents=True)
    escritor = cv2.VideoWriter(str(gravacoes / "andando.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 30, (1280, 720))
    for i in range(120):  # 4 s: o rosto vai de x 300 a x 980
        quadro = np.full((720, 1280, 3), 90, np.uint8)
        _rosto(quadro, 300 + round(680 * i / 119), 360)
        escritor.write(quadro)
    escritor.release()
    (pasta / "roteiro-de-edicao.json").write_text(json.dumps({
        "titulo": "Andando", "formato": "vertical",
        "trechos": [{"id": "T01", "arquivo": "gravacoes/andando.mp4", "inicio": 0, "fim": 4.0}]}), encoding="utf-8")

    r = rodar(MOTOR_EDICAO, [pasta, "--cpu", "--quadros", "0.3,3.7"], ambiente)

    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    for png in sorted((pasta / "quadro-chave").glob("*.png")):
        pele = np.argwhere(np.all(np.abs(np.asarray(Image.open(png).convert("RGB"), dtype=int) - (220, 180, 150)) < 25, axis=2))
        assert len(pele) > 1000, f"sem rosto em {png.name}"
        assert abs(pele[:, 1].mean() - 540) < 200, f"rosto fora do centro em {png.name}: x {pele[:, 1].mean():.0f}"


def test_foto_gif_silencio_e_apoio_curto_nao_quebram(pasta, ambiente):
    """Revisão da tarefa 21: GIF (o "-loop 1" não abre), um vídeo todo em silêncio (o ajuste de volume dava NaN) e um
    vídeo de apoio mais curto que o "dur" no layout "cima" (a sua faixa ficava dobrada depois que ele acabava)."""
    gravacoes, fotos = pasta / "material" / "gravacoes", pasta / "material" / "fotos"
    gravacoes.mkdir(parents=True)
    fotos.mkdir(parents=True)
    for nome, duracao in (("camera.mp4", 3), ("curto.mp4", 1)):
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=s=1280x720:d={duracao}",
                        "-c:v", "libx264", str(gravacoes / nome)], env=ambiente, check=True)
    Image.new("RGB", (400, 300), "red").save(fotos / "mapa.gif")
    (pasta / "roteiro-de-edicao.json").write_text(json.dumps({
        "titulo": "Sem som", "formato": "vertical", "arquivo_saida": "sem_som.mp4",
        "trechos": [{"id": "T01", "arquivo": "gravacoes/camera.mp4", "inicio": 0, "fim": 3,
                     "apoio": [{"arquivo": "gravacoes/curto.mp4", "em": 0.2, "dur": 2.5, "layout": "cima"}]},
                    {"id": "T02", "arquivo": "fotos/mapa.gif", "dur": 1.0}]}), encoding="utf-8")

    r = rodar(MOTOR_EDICAO, [pasta, "--cpu", "--rapido"], ambiente)
    q = rodar(MOTOR_EDICAO, [pasta, "--cpu", "--quadros", "2.0"], ambiente)

    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    assert q.returncode == 0, q.stdout[-2000:] + q.stderr[-2000:]
    _, _, duracao = sondar(pasta / "sem_som_rapido.mp4", ambiente)
    assert abs(duracao - 4.0) < 0.4
    quadro = Image.open(next((pasta / "quadro-chave").glob("*.png"))).convert("RGB")
    cima, baixo = quadro.crop((0, 0, 1080, 960)), quadro.crop((0, 960, 1080, 1920))
    assert cima.tobytes() != baixo.tobytes()  # aos 2 s o apoio já acabou: a tela volta inteira, sem a faixa repetida
