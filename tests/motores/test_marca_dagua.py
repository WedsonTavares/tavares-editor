"""Tarefa 41: a marca d'água do canal gravada na imagem pelos três motores.

Pedido do Wedson em 09/11: "uma pequena marca d'água minha, para ninguém ficar copiando", "bem discreto, para não
atrapalhar os Shorts; não pode atrapalhar a visão". O @ do canal, pequeno e meio transparente, no alto à esquerda (fora dos
botões e do título do YouTube e longe da legenda). O painel deixa o texto em marca-dagua.json na pasta do vídeo; sem esse
arquivo, o vídeo sai como sempre."""
import json
import shutil
import subprocess

import pytest
from PIL import Image, ImageChops

from tests.motores.conftest import MOTOR_DOC, MOTOR_EDICAO, MOTOR_MAPA, rodar

pytestmark = pytest.mark.lento

MARCA = {"texto": "@RomaEmMapas"}


def com_e_sem(pasta):
    """A mesma pasta duas vezes: uma com o marca-dagua.json, outra sem."""
    sem = pasta.parent / (pasta.name + " sem marca")
    shutil.copytree(pasta, sem)
    (pasta / "marca-dagua.json").write_text(json.dumps(MARCA, ensure_ascii=False), encoding="utf-8")
    return pasta, sem


def onde_mudou(com: Image.Image, sem: Image.Image, limiar: int = 10):
    """A caixa do que a marca mudou na imagem (ou None). No quadro tirado de um MP4, o limiar fica acima do ruído da
    compressão (que chega a uns 30 longe da marca, em poucos pontos espalhados)."""
    return ImageChops.difference(com.convert("RGB"), sem.convert("RGB")).convert("L").point(lambda v: 255 if v > limiar else 0).getbbox()


def discreta_no_alto_a_esquerda(caixa, largura, altura):
    assert caixa is not None, "a marca não apareceu"
    x0, y0, x1, y1 = caixa
    assert x0 < largura * 0.1 and y0 < altura * 0.12, caixa                      # no alto à esquerda
    assert x1 < largura * 0.5 and y1 < altura * 0.15, caixa                      # e só ali
    assert (x1 - x0) * (y1 - y0) < 0.02 * largura * altura, caixa                # pequena


def test_o_mapa_grava_a_marca_discreta_no_alto_a_esquerda(short_minimo, ambiente):
    com, sem = com_e_sem(short_minimo)
    for pasta in (com, sem):
        r = rodar(MOTOR_MAPA, [pasta, "--quadros", "1.5"], ambiente)
        assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    a, b = (Image.open(next((p / "quadro-chave").glob("*.png"))) for p in (com, sem))

    discreta_no_alto_a_esquerda(onde_mudou(a, b), *a.size)


def test_o_motor_de_edicao_grava_a_marca(tmp_path, ambiente):
    pasta = tmp_path / "01 - Minha viagem"
    pasta.mkdir()
    com, sem = com_e_sem(pasta)
    for p in (com, sem):
        r = rodar(MOTOR_EDICAO, [p, "--teste", "--quadros", "1"], ambiente)
        assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    a, b = (Image.open(next((p / "_teste" / "quadro-chave").glob("*.png"))) for p in (com, sem))

    discreta_no_alto_a_esquerda(onde_mudou(a, b), *a.size)


def quadro_do_video(video, segundo, destino, env):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(segundo), "-i", str(video), "-frames:v", "1", str(destino)],
                   env=env, check=True)
    return Image.open(destino)


def test_o_documentario_grava_a_marca(documentario_minimo, ambiente, tmp_path):
    com, sem = com_e_sem(documentario_minimo)
    for p in (com, sem):
        r = rodar(MOTOR_DOC, [p, "--teste", "--rapido"], ambiente)
        assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    a = quadro_do_video(com / "_teste" / "teste_longo_rapido.mp4", 3, tmp_path / "com.png", ambiente)
    b = quadro_do_video(sem / "_teste" / "teste_longo_rapido.mp4", 3, tmp_path / "sem.png", ambiente)

    discreta_no_alto_a_esquerda(onde_mudou(a, b, limiar=40), *a.size)
