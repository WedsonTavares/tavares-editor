"""Apoio para os testes de fumaça dos motores: FFmpeg no PATH, rodar o motor e medir o MP4."""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
MOTOR_MAPA = RAIZ / "motores" / "mapa" / "mapa_shorts.py"
MOTOR_DOC = RAIZ / "motores" / "documentario" / "montar_video.py"
MOTOR_EDICAO = RAIZ / "motores" / "edicao" / "editar_material.py"

VOZ = {"perfil": "7de80535", "nome": "IA", "modelo": "omnivoice", "idioma": "pt", "velocidade": 1.0, "num_step": 32}


@pytest.fixture(scope="session")
def ambiente(tmp_path_factory):
    """Variáveis de ambiente com um `ffmpeg` no PATH (o do sistema ou o do pacote imageio-ffmpeg).

    O PATH de teste não tem `ffprobe` de propósito quando ele não existe no sistema:
    os motores precisam funcionar só com o `ffmpeg`.
    """
    env = dict(os.environ)
    if not shutil.which("ffmpeg"):
        import imageio_ffmpeg

        pasta = tmp_path_factory.mktemp("bin")
        (pasta / "ffmpeg").symlink_to(imageio_ffmpeg.get_ffmpeg_exe())
        env["PATH"] = str(pasta) + os.pathsep + env.get("PATH", "")
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def rodar(motor, args, env, timeout=600):
    return subprocess.run([sys.executable, str(motor), *map(str, args)], env=env, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=timeout)


def eventos(saida):
    """Eventos de progresso: linhas que começam com '@@ ' seguidas de JSON."""
    return [json.loads(linha[3:]) for linha in saida.splitlines() if linha.startswith("@@ ")]


def sondar(video, env):
    """(largura, altura, duração em segundos) de um vídeo, lendo a saída do `ffmpeg -i`."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(video)], env=env, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    dur = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    tam = re.search(r"Video: .*?, (\d{2,5})x(\d{2,5})", r.stderr)
    assert dur and tam, r.stderr[-600:]
    segundos = int(dur.group(1)) * 3600 + int(dur.group(2)) * 60 + float(dur.group(3))
    return int(tam.group(1)), int(tam.group(2)), segundos


@pytest.fixture
def short_minimo(tmp_path):
    """Pasta de um Short de duas cenas, sem narração gravada."""
    pasta = tmp_path / "01 - Teste"
    pasta.mkdir()
    projeto = {
        "titulo": "Teste do motor", "arquivo_saida": "teste.mp4", "voz": VOZ, "fps": 30,
        "palavras_por_minuto": 165, "legendas": True,
        "cenas": [
            {"id": "S01", "texto": "Roma tinha um problema com piratas no mar.", "camera": [16.0, 37.8, 1.15],
             "elementos": [{"tipo": "territorio", "camada": "roma_67ac", "fica": True, "entrada": 0.6},
                           {"tipo": "titulo", "texto": "PIRATAS", "em": ":piratas", "y": 300}]},
            {"id": "S02", "texto": "Em três meses o mar ficou limpo.", "camera": [12.7, 41.3, 2.4],
             "elementos": [{"tipo": "faixa", "texto": "3 MESES", "em": ":meses", "y": 520, "tam": 56}]},
        ],
    }
    (pasta / "projeto.json").write_text(json.dumps(projeto, ensure_ascii=False), encoding="utf-8")
    return pasta


@pytest.fixture
def documentario_minimo(tmp_path):
    """Pasta de um documentário de uma seção com três imagens, sem narração gravada."""
    pasta = tmp_path / "01 - Teste longo"
    (pasta / "narracao").mkdir(parents=True)
    (pasta / "narracao" / "01.txt").write_text(
        "Esta é uma narração curta de teste, com algumas palavras para dar uns poucos segundos de vídeo.",
        encoding="utf-8")
    imagens = ["Pintura de teste A.jpg", "Pintura de teste B.jpg", "Pintura de teste C.jpg"]
    projeto = {
        "titulo": "Teste do documentário", "arquivo_saida": "teste_longo.mp4",
        "formato": {"largura": 1920, "altura": 1080, "fps": 30}, "pausa_entre_secoes_seg": 0.5,
        "segundos_por_imagem": 3, "volume_musica": 0.12, "voz": VOZ,
        "capa": {"imagem": imagens[0], "linha1": "TESTE", "linha2": "FUNCIONA?"},
        "descricao": ["Descrição de teste."], "tags": ["teste"],
        "secoes": [{"id": "01", "titulo": "Abertura", "texto": "narracao/01.txt", "imagens": imagens}],
    }
    (pasta / "projeto.json").write_text(json.dumps(projeto, ensure_ascii=False), encoding="utf-8")
    return pasta
