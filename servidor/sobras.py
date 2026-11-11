"""Tarefa 64 (11/11, pedido do Wedson): o que a montagem deixa na pasta do vídeo e nada mais usa depois do vídeo final.

Sai: a prévia (com o final pronto, a tela mostra o final), os quadros e o áudio montado do mapa (_render), o vídeo sem
áudio e a narração colada do documentário (o motor refaz os dois a cada montagem) e, em versoes/, as prévias e os vídeos
das versões mais velhas que a última guardada com vídeo. Fica: o vídeo final, a narração, as fotos, os projetos, os
clipes das cenas do documentário e os trechos do meu material (o ajuste e a versão de gancho aproveitam), e o vídeo da
última versão guardada, para comparar com o novo."""
import re
import shutil
from pathlib import Path

PREVIAS = ("_previa.mp4", "_rapido.mp4")  # o mapa grava "_previa"; o documentário e o meu material, "_rapido"


def depois_do_final(pasta: Path) -> int:
    """Apaga as sobras e devolve quantos bytes saíram. O que o Windows não deixa apagar (a prévia aberta no navegador)
    fica para a próxima montagem, sem erro."""
    montagem = pasta / "_montagem"
    sobras = [p for p in pasta.glob("*.mp4") if p.name.endswith(PREVIAS)]
    sobras += [pasta / "_render", montagem / "audio", *montagem.glob("video_sem_audio_*.mp4")]
    sobras += videos_velhos(pasta / "versoes")
    return sum(_apagar(p) for p in sobras if p.exists())


def videos_velhos(versoes: Path) -> list[Path]:
    """As prévias guardadas e os vídeos de todas as versões, menos os da última guardada com vídeo. A pasta que só tem a
    prévia (a montagem parou antes do final) não conta como a última."""
    if not versoes.is_dir():
        return []
    videos = [v for v in versoes.glob("*/*.mp4")]
    finais = [v for v in videos if not v.name.endswith(PREVIAS)]
    ultima = max((v.parent for v in finais), key=_quando, default=None)
    return [v for v in videos if v.name.endswith(PREVIAS) or v.parent != ultima]


def _quando(pasta: Path) -> tuple[str, int]:
    """versoes/<nome>-20261108-123645[-2]: a data e a hora do nome (a criada no mesmo segundo leva -2, -3...)."""
    achado = re.search(r"(\d{8}-\d{6})(?:-(\d+))?$", pasta.name)
    return (achado.group(1), int(achado.group(2) or 1)) if achado else ("", 0)


def _tamanho(p: Path) -> int:
    if not p.exists():
        return 0
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) if p.is_dir() else p.stat().st_size


def _apagar(p: Path) -> int:
    antes = _tamanho(p)
    if p.is_dir():
        shutil.rmtree(p, ignore_errors=True)  # o que estiver preso fica; o resto sai
    else:
        try:
            p.unlink()
        except OSError:
            pass
    return antes - _tamanho(p)
