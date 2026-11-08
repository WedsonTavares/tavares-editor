"""Conferência do vídeo final com o FFmpeg de verdade, em vídeos de teste feitos na hora."""
import subprocess

import pytest

from servidor.conferencia_video import ConferenteDeVideo, achar_ffmpeg

pytestmark = pytest.mark.lento


def fazer_video(destino, cor="blue", som=True, segundos=3):
    ffmpeg = achar_ffmpeg()
    args = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c={cor}:s=1080x1920:r=30:d={segundos}"]
    if som:
        args += ["-f", "lavfi", "-i", f"sine=frequency=330:sample_rate=48000:d={segundos}", "-af", "loudnorm=I=-14:TP=-1.5:LRA=7"]
    args += ["-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(destino)]
    subprocess.run(args, check=True)
    return destino


def item(relatorio, nome):
    return next(i for i in relatorio.itens if i.nome == nome)


def test_video_bom_passa_na_conferencia(tmp_path):
    relatorio = ConferenteDeVideo().conferir(fazer_video(tmp_path / "bom.mp4"), "vertical", 3.0, "Vídeo pronto")

    assert relatorio.ok, relatorio.problemas()


def test_video_mudo_reprova_o_audio(tmp_path):
    relatorio = ConferenteDeVideo().conferir(fazer_video(tmp_path / "mudo.mp4", som=False), "vertical", None, "")

    assert not item(relatorio, "Áudio").ok


def test_trecho_preto_aparece_na_conferencia(tmp_path):
    relatorio = ConferenteDeVideo().conferir(fazer_video(tmp_path / "preto.mp4", cor="black"), "vertical", None, "")

    assert not item(relatorio, "Quadros pretos").ok


def test_formato_errado_e_codificacao_pela_cpu_aparecem(tmp_path):
    relatorio = ConferenteDeVideo().conferir(fazer_video(tmp_path / "v.mp4"), "longo", None,
                                             "Aviso: NVENC indisponível; codificando pela CPU")

    assert not item(relatorio, "Resolução").ok and not item(relatorio, "Codificação").ok
