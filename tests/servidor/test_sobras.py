"""Tarefa 64 (11/11, pedido do Wedson): os arquivos mortos que a montagem deixava na pasta do vídeo. O vídeo 03 do Roma
ocupava 672 MB, e só 144 eram o vídeo final: o resto eram os quadros da prévia (185 MB), a prévia, o áudio montado e duas
cópias inteiras do vídeo em versoes/. Pronto o vídeo final, sai o que nada mais usa; em versoes/ fica só o último vídeo
guardado, para comparar com o novo."""
from pathlib import Path

from servidor import sobras


def criar(pasta: Path, *nomes: str) -> None:
    for nome in nomes:
        (pasta / nome).parent.mkdir(parents=True, exist_ok=True)
        (pasta / nome).write_bytes(b"x" * 1000)


def restam(pasta: Path) -> list[str]:
    return sorted(p.relative_to(pasta).as_posix() for p in pasta.rglob("*") if p.is_file())


def test_pronto_o_final_saem_a_previa_e_os_quadros_do_mapa(tmp_path):
    criar(tmp_path, "03_Lagos.mp4", "03_Lagos_previa.mp4", "_render/quadros_540x960_15/00001.jpg",
          "_render/quadros_540x960_15/assinatura.txt", "_render/audio_final.wav",
          "audio/S01.wav", "projeto.json", "quadro-chave/quadro_01.png", "figurinhas/karl.png", "legendas.srt")

    assert sobras.depois_do_final(tmp_path) == 4000

    assert restam(tmp_path) == ["03_Lagos.mp4", "audio/S01.wav", "figurinhas/karl.png", "legendas.srt", "projeto.json",
                                "quadro-chave/quadro_01.png"]
    assert not (tmp_path / "_render").exists()


def test_no_documentario_e_no_meu_material_ficam_os_clipes_e_os_trechos(tmp_path):
    """O motor do documentário refaz o vídeo sem áudio e a narração colada a cada montagem; os clipes das cenas e os
    trechos do meu material ficam, porque o ajuste e a versão de gancho aproveitam."""
    criar(tmp_path, "01_Missa.mp4", "01_Missa_legendado.mp4", "01_Missa_rapido.mp4",
          "_montagem/video_sem_audio_1920x1080.mp4", "_montagem/audio/narracao_completa.wav", "_montagem/audio/01.wav",
          "_montagem/clips_1920x1080_30_e70d9f/0001_cena.mp4", "_montagem/stills_1920x1080/0001.jpg",
          "_montagem/edicao/trecho_01.mp4", "narracao/S01.wav", "material/gravacoes/camera.mp4")

    sobras.depois_do_final(tmp_path)

    assert restam(tmp_path) == ["01_Missa.mp4", "01_Missa_legendado.mp4", "_montagem/clips_1920x1080_30_e70d9f/0001_cena.mp4",
                                "_montagem/edicao/trecho_01.mp4", "_montagem/stills_1920x1080/0001.jpg",
                                "material/gravacoes/camera.mp4", "narracao/S01.wav"]


def test_em_versoes_fica_so_o_ultimo_video_guardado(tmp_path):
    """A pasta de narração, mais nova e sem vídeo, não conta; os projetos e os textos de cada versão ficam."""
    criar(tmp_path, "03_Lagos.mp4",
          "versoes/09-montagem-20261108-120000/03_Lagos.mp4", "versoes/09-montagem-20261108-120000/03_Lagos_previa.mp4",
          "versoes/10-ajuste-v0-20261108-123156/03_Lagos.mp4", "versoes/10-ajuste-v0-20261108-123156/projeto.json",
          "versoes/10-ajuste-v1-20261108-123645/03_Lagos.mp4", "versoes/10-ajuste-v1-20261108-123645-2/03_Lagos.mp4",
          "versoes/10-ajuste-v1-20261108-123645-2/03_Lagos_previa.mp4",
          "versoes/10-ajuste-v1-20261108-123645-2/projeto.json", "versoes/08-narracao-conferencia-20261108-130000/S09.wav")

    sobras.depois_do_final(tmp_path)

    assert restam(tmp_path) == ["03_Lagos.mp4", "versoes/08-narracao-conferencia-20261108-130000/S09.wav",
                                "versoes/10-ajuste-v0-20261108-123156/projeto.json",
                                "versoes/10-ajuste-v1-20261108-123645-2/03_Lagos.mp4",
                                "versoes/10-ajuste-v1-20261108-123645-2/projeto.json"]


def test_a_montagem_que_parou_na_previa_nao_leva_o_ultimo_video(tmp_path):
    """O vídeo 08 do Roma: a última pasta guardada só tem a prévia (a montagem parou antes do final). O último vídeo de
    verdade é o da pasta anterior, e ele fica."""
    criar(tmp_path, "08_Morro.mp4",
          "versoes/10-ajuste-v0-20261109-152526/08_Morro.mp4",
          "versoes/09-montagem-20261109-153022/08_Morro.mp4", "versoes/09-montagem-20261109-153022/08_Morro_previa.mp4",
          "versoes/09-montagem-20261109-153415/08_Morro_previa.mp4")

    sobras.depois_do_final(tmp_path)

    assert restam(tmp_path) == ["08_Morro.mp4", "versoes/09-montagem-20261109-153022/08_Morro.mp4"]


def test_a_previa_aberta_no_navegador_fica_para_a_proxima_sem_erro(tmp_path, monkeypatch):
    """No Windows, o arquivo que o navegador está tocando não sai; o resto sai, e a montagem não falha por isso."""
    criar(tmp_path, "03_Lagos.mp4", "03_Lagos_previa.mp4", "_render/audio_final.wav")
    apagar = Path.unlink

    def presa(self, *args, **kwargs):
        if self.name.endswith("_previa.mp4"):
            raise PermissionError("o arquivo está aberto em outro programa")
        return apagar(self, *args, **kwargs)

    monkeypatch.setattr(Path, "unlink", presa)

    assert sobras.depois_do_final(tmp_path) == 1000
    assert restam(tmp_path) == ["03_Lagos.mp4", "03_Lagos_previa.mp4"]
