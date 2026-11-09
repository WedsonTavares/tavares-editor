"""O áudio do vídeo final abaixo do pico que a conferência exige (−1 dBTP). No Short 07 (09/11) o pico saiu em −0,4: o
limitador do FFmpeg vem com o "nível automático" ligado, que sobe o som de volta até 0 dB depois de limitar."""
import re
import subprocess

import pytest

from tests.motores.conftest import MOTOR_MAPA, rodar

pytestmark = pytest.mark.lento


def pico_real(video, env) -> float:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-af", "ebur128=peak=true", "-f", "null", "-"],
                       env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    achado = re.findall(r"Peak:\s+(-?[\d.]+|-inf)\s+dBFS", r.stderr)
    assert achado, r.stderr[-800:]
    return float(achado[-1]) if achado[-1] != "-inf" else -99.0


def som_forte(caminho, segundos, freq, amplitude):
    """Um WAV forte, com picos no limite: o que faz o limitador entrar em ação, como voz, música e efeitos somados."""
    import math
    import random
    import struct
    import wave
    rnd, taxa = random.Random(1), 24000
    with wave.open(str(caminho), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(taxa)
        amostras = [int(32000 * max(-1.0, min(1.0, amplitude * (math.sin(2 * math.pi * freq * i / taxa) + 0.6 * rnd.uniform(-1, 1)))))
                    for i in range(int(taxa * segundos))]
        w.writeframes(struct.pack(f"<{len(amostras)}h", *amostras))


def test_titulo_e_faixa_compridos_encolhem_para_caber_na_tela(short_minimo, ambiente):
    """Short 07 (09/11): "PONTE DE TRAJANO · 105 D.C." encostava nas duas bordas. Texto que não cabe encolhe; o que
    cabe sai como sempre."""
    import json
    import shutil
    from PIL import Image, ImageChops
    sem = short_minimo.parent / "sem-texto"
    shutil.copytree(short_minimo, sem)
    projeto = json.loads((short_minimo / "projeto.json").read_text(encoding="utf-8"))
    projeto["cenas"][0]["elementos"] = [
        {"tipo": "titulo", "texto": "PONTE DE TRAJANO · 105 D.C. E O MEDO", "em": "S01", "y": 300, "tam": 110},
        {"tipo": "faixa", "texto": "UM IMPÉRIO INTEIRO ESPERANDO NA ESTRADA DE ROMA", "em": "S01", "y": 700, "tam": 56}]
    (short_minimo / "projeto.json").write_text(json.dumps(projeto, ensure_ascii=False), encoding="utf-8")
    projeto["cenas"][0]["elementos"] = []
    (sem / "projeto.json").write_text(json.dumps(projeto, ensure_ascii=False), encoding="utf-8")

    for pasta in (short_minimo, sem):
        r = rodar(MOTOR_MAPA, [pasta, "--quadros", "1.5"], ambiente)
        assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    com_texto, sem_texto = (Image.open(next((p / "quadro-chave").glob("*.png"))).convert("RGB") for p in (short_minimo, sem))
    diferenca = ImageChops.difference(com_texto, sem_texto).convert("L").point(lambda v: 255 if v > 12 else 0)

    for x0, x1 in ((0, 16), (1064, 1080)):  # nada do título nem da faixa encosta nas bordas
        assert diferenca.crop((x0, 0, x1, 1300)).getbbox() is None, f"texto na borda x={x0}"
    assert diferenca.crop((16, 230, 1064, 380)).getbbox() is not None  # e o título está lá


def test_o_pico_do_audio_fica_abaixo_de_menos_1_dbtp(short_minimo, ambiente):
    (short_minimo / "audio").mkdir()
    som_forte(short_minimo / "audio" / "S01.wav", 3.0, 180, 0.9)  # a narração que o loudnorm leva a −15 LUFS
    (short_minimo / "musica").mkdir()
    som_forte(short_minimo / "musica" / "trilha.wav", 6.0, 90, 1.0)
    import json
    projeto = json.loads((short_minimo / "projeto.json").read_text(encoding="utf-8"))
    projeto.update({"volume_musica": 0.6, "volume_efeitos": 2.5})  # a soma passa do teto: o limitador tem de segurar
    (short_minimo / "projeto.json").write_text(json.dumps(projeto, ensure_ascii=False), encoding="utf-8")

    r = rodar(MOTOR_MAPA, [short_minimo, "--teste", "--ate", "4"], ambiente)

    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    assert pico_real(short_minimo / "_teste" / "teste.mp4", ambiente) <= -1.0
