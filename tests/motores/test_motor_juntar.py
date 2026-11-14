"""Tarefa 99, o 3.0: a junção do vídeo longo ("n pode parecer junção, no fim deve ficar liso"). Os takes são emendados
com a imagem codificada uma vez só, a música entra contínua por cima de tudo, os capítulos ganham os tempos do vídeo
inteiro (o primeiro em 0:00) e cada emenda é medida: a que destoa dos quadros vizinhos aparece no relatório."""
import json
import subprocess
from pathlib import Path

import pytest

from tests.motores.conftest import RAIZ, VOZ, eventos, rodar

pytestmark = pytest.mark.lento
MOTOR_JUNTAR = RAIZ / "motores" / "mapa" / "juntar.py"
FALA = "O porto de Antofagasta cresceu com o salitre e com o cobre, e a Bolívia perdeu tudo isso numa guerra."


def ffmpeg(*args):
    import shutil
    exe = shutil.which("ffmpeg")
    if not exe:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([exe, "-y", "-nostdin", "-hide_banner", "-loglevel", "error", *map(str, args)], check=True)
    return exe


def duracao(exe, arquivo):
    r = subprocess.run([exe, "-hide_banner", "-i", str(arquivo)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    h, mi, s = __import__("re").search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr).groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def preparar(tmp_path, segundo_take_destoa=False):
    """Dois takes de 13,02 s (duas cenas de 6 s cada, com os respiros do projeto), cortados de um vídeo contínuo (ou o
    segundo de outra cor), a narração de cada cena e a música do vídeo."""
    pasta = tmp_path / "video"
    fonte = tmp_path / "fonte.mp4"
    ffmpeg("-f", "lavfi", "-i", "testsrc2=s=1920x1080:r=30:d=26.04", "-f", "lavfi", "-i", "sine=frequency=440:duration=26.04",
           "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", fonte)
    for n, (ini, cor) in enumerate(((0.0, None), (13.02, "red" if segundo_take_destoa else None)), 1):
        d = pasta / "takes" / f"{n:02d}"
        (d / "audio").mkdir(parents=True)
        for cid in ("S01", "S02"):
            ffmpeg("-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "6", d / "audio" / f"{cid}.wav")
        if cor:
            ffmpeg("-f", "lavfi", "-i", f"color=c={cor}:s=1920x1080:r=30:d=13.02", "-f", "lavfi", "-i",
                   "sine=frequency=330:duration=13.02", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                   "-c:a", "aac", "-shortest", d / "t.mp4")
        else:
            ffmpeg("-ss", ini, "-i", fonte, "-t", 13.02, "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                   "-c:a", "aac", d / "t.mp4")
        projeto = {"titulo": f"Take {n}", "arquivo_saida": "t.mp4", "voz": VOZ, "fps": 30, "tema": "atlas2",
                   "formato": "deitado", "respiro_inicial": 0.0, "pausa_entre_cenas": 0.12, "respiro_final": 0.9,
                   "cenas": [{"id": "S01", "texto": FALA, "camera": [-70.4, -23.6, 2.0]},
                             {"id": "S02", "texto": FALA, "camera": [-68.0, -21.0, 2.0]}],
                   "capitulos": [{"titulo": f"Capítulo {2 * n - 1}", "em": "S01"}, {"titulo": f"Capítulo {2 * n}", "em": "S02"}]}
        (d / "projeto.json").write_text(json.dumps(projeto, ensure_ascii=False), encoding="utf-8")
    (pasta / "musica").mkdir()
    ffmpeg("-f", "lavfi", "-i", "sine=frequency=220:duration=10", pasta / "musica" / "faixa.wav")
    return pasta


def test_os_takes_viram_um_video_so_com_os_capitulos_e_a_emenda_lisa(tmp_path, ambiente):
    pasta = preparar(tmp_path)

    r = rodar(MOTOR_JUNTAR, [pasta, "--saida", "longo.mp4", "--progresso-json"], ambiente)

    assert r.returncode == 0, r.stdout + r.stderr
    exe = ffmpeg("-version")
    assert abs(duracao(exe, pasta / "longo.mp4") - 26.04) < 0.3
    caps = json.loads((pasta / "capitulos.json").read_text(encoding="utf-8"))
    assert [c["tempo"] for c in caps["capitulos"]] == ["00:00", "00:06", "00:13", "00:19"]
    assert [round(c["segundos"], 1) for c in caps["capitulos"]] == [0.0, 6.1, 13.0, 19.1]
    assert caps["avisos"] == ["o capítulo \"Capítulo 1\" tem menos de 10 s", "o capítulo \"Capítulo 2\" tem menos de 10 s",
                              "o capítulo \"Capítulo 3\" tem menos de 10 s", "o capítulo \"Capítulo 4\" tem menos de 10 s"]
    emendas = json.loads((pasta / "emendas.json").read_text(encoding="utf-8"))
    assert len(emendas) == 1 and emendas[0]["lisa"], emendas
    assert "lisa" in r.stdout
    # tarefa 100e: o painel acompanha a junção e confere o vídeo inteiro com o que ela mediu
    fases = [e["fase"] for e in eventos(r.stdout)]
    assert "juntar" in fases and fases[-1] == "pronto"
    assert (caps["arquivo"], caps["fps"]) == ("longo.mp4", 30) and abs(caps["duracao"] - 26.04) < 0.3
    assert [(tk["take"], round(tk["comeca"], 1)) for tk in caps["takes"]] == [("01", 0.0), ("02", 13.0)]


def test_a_emenda_que_aparece_e_acusada(tmp_path, ambiente):
    pasta = preparar(tmp_path, segundo_take_destoa=True)

    r = rodar(MOTOR_JUNTAR, [pasta], ambiente)

    assert r.returncode == 0, r.stdout + r.stderr
    emendas = json.loads((pasta / "emendas.json").read_text(encoding="utf-8"))
    assert emendas and not emendas[0]["lisa"], emendas
    assert "APARECE" in r.stdout
