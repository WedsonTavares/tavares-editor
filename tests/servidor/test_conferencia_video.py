"""Conferência do vídeo final com o FFmpeg de verdade, em vídeos de teste feitos na hora."""
import subprocess

import pytest

from servidor.conferencia_video import ConferenteDeVideo, achar_ffmpeg

pytestmark = pytest.mark.lento


def fazer_video(destino, cor="blue", som=True, segundos=3, qps=30):
    ffmpeg = achar_ffmpeg()
    args = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c={cor}:s=1080x1920:r={qps}:d={segundos}"]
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


def test_o_video_a_60_quadros_passa_quando_o_projeto_pede_60(tmp_path):
    """Tarefa 92: o Atlas 2.0 sai a 60 qps; os outros visuais continuam conferidos a 30."""
    video = fazer_video(tmp_path / "sessenta.mp4", qps=60)

    assert item(ConferenteDeVideo().conferir(video, "vertical", 3.0, "", fps_esperado=60), "Quadros por segundo").ok
    trinta = item(ConferenteDeVideo().conferir(video, "vertical", 3.0, ""), "Quadros por segundo")
    assert not trinta.ok and "esperado 30" in trinta.detalhe
