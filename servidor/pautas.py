"""As pautas do canal (pautas.json na pasta do canal) e o vídeo que nasce de uma delas (tarefa 27).

A pauta traz o título em português, o original do canal modelo, os fatos e o que ainda falta conferir. O vídeo criado
dela ganha um pauta.md na própria pasta: o roteiro só lê a pasta do vídeo, então os fatos precisam estar ali.

O pautas.json guarda qual vídeo saiu de cada pauta (o id e a pasta). A pauta só conta como feita enquanto esse vídeo
existe no painel com a mesma pasta: apagado, a pauta volta para "para fazer"; e um vídeo novo que herde o id do apagado
não se confunde com ela.
"""
import json
import os
import re
import threading
from contextlib import contextmanager
from pathlib import Path

ARQUIVO = "pautas.json"
PAUTA_DO_VIDEO = "pauta.md"
TAMANHO_DO_TITULO = 120
_A_CONFERIR = re.compile(r"^\s*[-*]?\s*A conferir[^:]*:\s*(.+)$", re.IGNORECASE | re.MULTILINE)
_TEXTOS = ("titulo", "original", "views_do_original", "tema", "notas")
_TRAVA = threading.Lock()


class PautaNaoAchada(Exception):
    pass


class PautaJaFeita(Exception):
    def __init__(self, video_id: int):
        super().__init__(video_id)
        self.video_id = video_id


@contextmanager
def uma_de_cada_vez():
    """Conferir que a pauta está livre e marcar o vídeo dela, sem dois cliques criarem dois vídeos da mesma pauta."""
    with _TRAVA:
        yield


def _texto(valor) -> str | None:
    if valor is None:
        return None
    if isinstance(valor, list):
        return "\n".join(str(v) for v in valor)
    return str(valor)


def ler(pasta_canal: Path) -> list[dict]:
    """As pautas aprovadas do canal, na ordem do número. Sem arquivo, com ele quebrado ou com campo de tipo estranho,
    fica só o que dá para usar."""
    try:
        dados = json.loads((pasta_canal / ARQUIVO).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    pautas = []
    for p in dados if isinstance(dados, list) else []:
        if not (isinstance(p, dict) and isinstance(p.get("numero"), int) and p.get("titulo")) or p.get("aprovada") is False:
            continue
        pauta = {**p, **{k: _texto(p.get(k)) for k in _TEXTOS}}
        pauta["titulo"] = " ".join(pauta["titulo"].split())[:TAMANHO_DO_TITULO]
        pautas.append(pauta)
    return sorted(pautas, key=lambda p: p["numero"])


def video_da_pauta(pauta: dict, videos: dict[int, str]) -> int | None:
    """O vídeo que saiu da pauta, se ainda existe no painel com a mesma pasta. `videos`: id -> pasta, do canal."""
    video_id = pauta.get("video_id")
    if not isinstance(video_id, int) or video_id not in videos:
        return None
    return video_id if pauta.get("video_pasta") == videos[video_id] else None


def a_conferir(pauta: dict) -> list[str]:
    """As linhas "A conferir antes de gravar: ..." das notas: o que o roteiro precisa confirmar em fonte."""
    return [m.group(1).strip() for m in _A_CONFERIR.finditer(pauta.get("notas") or "")]


def pauta_livre(pasta_canal: Path, numero: int, videos: dict[int, str]) -> dict:
    pauta = next((p for p in ler(pasta_canal) if p["numero"] == numero), None)
    if pauta is None:
        raise PautaNaoAchada(numero)
    if (feito := video_da_pauta(pauta, videos)) is not None:
        raise PautaJaFeita(feito)
    return pauta


def marcar_video(pasta_canal: Path, numero: int, video_id: int, pasta_video: Path) -> None:
    arq = pasta_canal / ARQUIVO
    dados = json.loads(arq.read_text(encoding="utf-8"))
    for p in dados:
        if isinstance(p, dict) and p.get("numero") == numero:
            p["video_id"], p["video_pasta"] = video_id, str(pasta_video)
    temp = arq.with_suffix(".tmp")
    temp.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temp, arq)


def do_video(pasta_canal: Path, pasta_video: Path) -> dict | None:
    """A pauta de onde o vídeo saiu (pela pasta marcada no pautas.json), ou None."""
    return next((p for p in ler(pasta_canal) if p.get("video_pasta") == str(pasta_video)), None)


def escrever_no_video(pasta_video: Path, pauta: dict) -> None:
    linhas = [f"# Pauta {pauta['numero']:02d}: {pauta['titulo']}", ""]
    if pauta.get("original"):
        views = f" ({pauta['views_do_original']} views)" if pauta.get("views_do_original") else ""
        linhas.append(f"Original do canal modelo: {pauta['original']}{views}.")
    if pauta.get("tema"):
        linhas.append(f"Tema: {pauta['tema']}.")
    linhas += ["", "## Fatos", "", (pauta.get("notas") or "(a pauta não trouxe fatos: pesquise e confira em fonte)").strip(), ""]
    if conferir := a_conferir(pauta):
        linhas += ["## A conferir antes de gravar", "", *[f"- {c}" for c in conferir], ""]
    (pasta_video / PAUTA_DO_VIDEO).write_text("\n".join(linhas), encoding="utf-8")
