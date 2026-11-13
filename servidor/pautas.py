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
from datetime import datetime
from pathlib import Path

ARQUIVO = "pautas.json"
NOVAS = "pautas-novas.json"   # o lote que a etapa 5 escreve; o painel numera e junta ao pautas.json, para a aprovação 2
PAUTA_DO_VIDEO = "pauta.md"
MAXIMO_NO_LOTE = 20
TAMANHO_DO_TITULO = 120
_A_CONFERIR = re.compile(r"^\s*[-*]?\s*A conferir[^:]*:\s*(.+)$", re.IGNORECASE | re.MULTILINE)
_TEXTOS = ("titulo", "original", "views_do_original", "tema", "notas")
_TRAVA = threading.Lock()


class PautaNaoAchada(Exception):
    pass


class PautaNaoAprovada(Exception):
    pass


class PautasInvalidas(Exception):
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
    """As pautas do canal, na ordem do número: as aprovadas e as que esperam a aprovação 2 ("aprovada": null). As
    descartadas ficam de fora. Pauta sem o campo conta como aprovada (as que vieram do Roma em Mapas). Sem arquivo,
    com ele quebrado ou com campo de tipo estranho, fica só o que dá para usar."""
    try:
        dados = json.loads((pasta_canal / ARQUIVO).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    pautas = []
    for p in dados if isinstance(dados, list) else []:
        if not (isinstance(p, dict) and isinstance(p.get("numero"), int) and p.get("titulo")) or p.get("aprovada") is False:
            continue
        pauta = {**p, **{k: _texto(p.get(k)) for k in _TEXTOS}, "aprovada": p.get("aprovada", True)}
        pauta["titulo"] = " ".join(pauta["titulo"].split())[:TAMANHO_DO_TITULO]
        pautas.append(pauta)
    return sorted(pautas, key=lambda p: p["numero"])


def descartadas(pasta_canal: Path) -> list[dict]:
    """As pautas que você descartou na aprovação 2: o próximo lote não as propõe de novo."""
    try:
        dados = json.loads((pasta_canal / ARQUIVO).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [p for p in dados if isinstance(dados, list) and isinstance(p, dict) and p.get("aprovada") is False and p.get("titulo")]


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
    if pauta["aprovada"] is not True:
        raise PautaNaoAprovada(numero)
    return pauta


def _mudar(pasta_canal: Path, numero: int, **campos) -> bool:
    arq = pasta_canal / ARQUIVO
    dados = json.loads(arq.read_text(encoding="utf-8"))
    achou = False
    for p in dados:
        if isinstance(p, dict) and p.get("numero") == numero:
            p.update(campos)
            achou = True
    _gravar(arq, dados)
    return achou


def _gravar(arq: Path, dados: list) -> None:
    temp = arq.with_suffix(".tmp")
    temp.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temp, arq)


def marcar_video(pasta_canal: Path, numero: int, video_id: int, pasta_video: Path) -> None:
    _mudar(pasta_canal, numero, video_id=video_id, video_pasta=str(pasta_video))


def decidir(pasta_canal: Path, numero: int, aprovada: bool) -> None:
    """A aprovação 2, pauta por pauta: aprovada vira vídeo com um clique; descartada sai da lista (fica no arquivo)."""
    with uma_de_cada_vez():
        if not (pasta_canal / ARQUIVO).exists() or not _mudar(pasta_canal, numero, aprovada=aprovada):
            raise PautaNaoAchada(numero)


def receber_novas(pasta_canal: Path, ultimo_video: int) -> int:
    """Junta o lote da etapa 5 ao pautas.json, numerado depois da última pauta e do último vídeo, esperando a aprovação 2.
    Devolve quantas entraram."""
    arq_novas = pasta_canal / NOVAS
    try:
        bruto = json.loads(arq_novas.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise PautasInvalidas("O Claude não entregou o pautas-novas.json. Veja o log e rode de novo.") from None
    except ValueError as e:
        raise PautasInvalidas(f"O pautas-novas.json não é um JSON válido ({e}). Rode de novo.") from None
    lote = bruto.get("pautas") if isinstance(bruto, dict) else None
    if not isinstance(lote, list) or not lote:
        raise PautasInvalidas('O pautas-novas.json precisa da lista "pautas". Rode de novo.')
    validas = [p for p in lote if isinstance(p, dict) and isinstance(p.get("titulo"), str) and p["titulo"].strip()][:MAXIMO_NO_LOTE]
    if not validas:
        raise PautasInvalidas("Nenhuma pauta do lote tem título. Rode de novo.")
    with uma_de_cada_vez():
        arq = pasta_canal / ARQUIVO
        try:
            dados = json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else []
        except ValueError:
            dados = None
        if not isinstance(dados, list):  # quebrado: regravar apagaria as pautas aprovadas e as já feitas
            raise PautasInvalidas("O pautas.json do canal não dá para ler, e o lote novo não foi juntado a ele para não "
                                  "apagar nada. Confira o arquivo na pasta do canal (o lote ficou em pautas-novas.json).")
        # o lote novo substitui as pendentes do anterior (o que viraliza muda rápido); aprovadas e feitas ficam
        dados = [p for p in dados if not (isinstance(p, dict) and "aprovada" in p and p["aprovada"] is None)]
        numeros = [p["numero"] for p in dados if isinstance(p, dict) and isinstance(p.get("numero"), int)]
        proximo = max(numeros + [ultimo_video], default=0) + 1
        hoje = datetime.now().isoformat(timespec="minutes")
        for n, p in enumerate(validas):
            dados.append({"numero": proximo + n, **{k: _texto(p.get(k)) for k in _TEXTOS},
                          "titulo": " ".join(p["titulo"].split())[:TAMANHO_DO_TITULO], "aprovada": None, "lote": hoje})
        _gravar(arq, dados)
        arq_novas.unlink()
    return len(validas)


def acrescentar_do_dia(pasta_canal: Path, novas: list[dict], ultimo_video: int, hoje: str) -> list[int]:
    """Tarefa 84: junta as pautas da busca do dia ao pautas.json, esperando a aprovação 2, numeradas depois da última
    pauta e do último vídeo. Ao contrário do lote da etapa 5, não tira as pendentes: só acrescenta. O por que agora e as
    fontes entram também nas notas, para irem ao pauta.md do vídeo. Devolve os números."""
    with uma_de_cada_vez():
        arq = pasta_canal / ARQUIVO
        try:
            dados = json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else []
        except ValueError:
            dados = None
        if not isinstance(dados, list):  # quebrado: regravar apagaria as pautas aprovadas e as já feitas
            raise PautasInvalidas("O pautas.json do canal não dá para ler, e as pautas do dia não foram juntadas a ele "
                                  "para não apagar nada. Confira o arquivo na pasta do canal.")
        numeros = [p["numero"] for p in dados if isinstance(p, dict) and isinstance(p.get("numero"), int)]
        proximo = max(numeros + [ultimo_video], default=0) + 1
        quando = datetime.now().isoformat(timespec="minutes")
        entraram = []
        for n, p in enumerate(novas):
            por_que = " ".join((_texto(p.get("por_que_agora")) or "").split())
            fontes = [f.strip() for f in p.get("fontes") or [] if isinstance(f, str) and f.strip()]
            notas = "\n".join(x for x in [(_texto(p.get("notas")) or "").rstrip(),
                                          f"- Por que agora: {por_que}" if por_que else "",
                                          *[f"- Fonte: {f}" for f in fontes]] if x)
            dados.append({"numero": proximo + n, **{k: _texto(p.get(k)) for k in _TEXTOS},
                          "titulo": " ".join(p["titulo"].split())[:TAMANHO_DO_TITULO], "notas": notas, "aprovada": None,
                          "lote": quando, "do_dia": hoje, "vale_ate": p.get("vale_ate"), "por_que_agora": por_que or None,
                          "fontes": fontes})
            entraram.append(proximo + n)
        _gravar(arq, dados)
    return entraram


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
