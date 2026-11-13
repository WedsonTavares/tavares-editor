"""O tempo de criação de cada vídeo (pedido do Wedson em 13/11: "além do custo do vídeo e dos tokens, coloque o tempo de
criação dele: demorou meia hora, uma hora, 30 minutos").

O tempo vem dos logs das etapas: cada rodada grava logs/NN-etapa-AAAAMMDD-HHMMSS.log, com a hora em cada linha, e vai da
primeira à última linha. Não precisa de nada novo nas etapas, e os vídeos já feitos também ganham o tempo.
- trabalho: a soma das rodadas (o tempo das máquinas: o Claude, a voz, o motor);
- do começo ao fim: da primeira linha do primeiro log à última do último (conta também as suas aprovações e as esperas).
"""
import re
from datetime import datetime, timedelta
from pathlib import Path

NOME = re.compile(r"^\d{2}-([a-z0-9-]+?)-(\d{8})-(\d{6})\.log$")
HORA = re.compile(r"^\[(\d{2}):(\d{2}):(\d{2})\]")


def _rodada(arq: Path) -> tuple[str, datetime, datetime] | None:
    achado = NOME.match(arq.name)
    if not achado:
        return None
    etapa, dia, hora = achado.groups()
    try:
        atual = datetime.strptime(dia + hora, "%Y%m%d%H%M%S")
        linhas = arq.read_text(encoding="utf-8", errors="replace").splitlines()
    except (ValueError, OSError):
        return None
    inicio = fim = None
    for linha in linhas:
        h = HORA.match(linha)
        if not h:
            continue
        momento = atual.replace(hour=int(h.group(1)), minute=int(h.group(2)), second=int(h.group(3)))
        if momento < atual - timedelta(minutes=5):  # a hora voltou: virou o dia no meio da rodada
            momento += timedelta(days=1)
        atual = momento
        inicio = inicio or momento
        fim = momento
    return (etapa, inicio, fim) if inicio else None


def resumo(pasta: Path) -> dict | None:
    """O tempo do vídeo, por etapa (na ordem em que rodaram), ou None sem nenhum log."""
    rodadas = [r for arq in sorted((Path(pasta) / "logs").glob("*.log")) if (r := _rodada(arq))]
    if not rodadas:
        return None
    por_etapa: dict[str, dict] = {}
    for etapa, inicio, fim in sorted(rodadas, key=lambda r: r[1]):
        e = por_etapa.setdefault(etapa, {"etapa": etapa, "duracao_s": 0, "rodadas": 0})
        e["duracao_s"] += int((fim - inicio).total_seconds())
        e["rodadas"] += 1
    comeco, fim = min(r[1] for r in rodadas), max(r[2] for r in rodadas)
    return {"trabalho_s": sum(e["duracao_s"] for e in por_etapa.values()),
            "do_comeco_ao_fim_s": int((fim - comeco).total_seconds()), "por_etapa": list(por_etapa.values())}


def em_palavras(segundos: float) -> str:
    """45 s, 29 min, 1 h 05 min."""
    s = int(round(segundos))
    if s < 60:
        return f"{s} s"
    m = s // 60
    return f"{m} min" if m < 60 else f"{m // 60} h {m % 60:02d} min"
