"""Tarefa 67: o painel levava para todo vídeo a primeira música da pasta do canal (em ordem alfabética). Com várias faixas,
todo vídeo saía com a mesma. Agora a faixa muda de vídeo para vídeo, pela ordem; a que o vídeo já tem não troca."""
from pathlib import Path

from servidor.etapas import Etapas


def canal_com(tmp_path, *faixas) -> Path:
    pasta = tmp_path / "canal"
    (pasta / "musica").mkdir(parents=True)
    for nome in faixas:
        (pasta / "musica" / nome).write_bytes(b"ID3")
    (pasta / "musica" / "LEIA.txt").write_text("ponha aqui a música", encoding="utf-8")
    return pasta


def trazer(tmp_path, canal, numero):
    pasta = tmp_path / f"video{numero}"
    pasta.mkdir()
    linhas = []
    Etapas._trazer_musica_do_canal(pasta, {"canal_pasta": str(canal), "numero": numero}, linhas.append)
    return sorted(p.name for p in (pasta / "musica").glob("*")), linhas


def test_cada_video_leva_a_proxima_faixa_do_canal(tmp_path):
    canal = canal_com(tmp_path, "a-curiosidade.mp3", "b-suspense.mp3", "c-aventura.mp3")

    escolhidas = [trazer(tmp_path, canal, n)[0] for n in (1, 2, 3, 4)]

    assert escolhidas == [["a-curiosidade.mp3"], ["b-suspense.mp3"], ["c-aventura.mp3"], ["a-curiosidade.mp3"]]


def test_sem_musica_no_canal_o_log_avisa(tmp_path):
    musicas, linhas = trazer(tmp_path, canal_com(tmp_path), 1)

    assert musicas == [] and any("Sem música" in linha for linha in linhas)
