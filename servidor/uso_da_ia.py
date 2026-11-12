"""Quanto de IA cada vídeo gastou (pedido do Wedson em 12/11: "tem como registrar quantos tokens ou quantos % se gastou em
um vídeo? assim consigo precificar cada vídeo x retorno").

Cada chamada do Claude anota, na pasta onde rodou (a do vídeo, nas etapas do vídeo), a etapa, o modelo, o esforço e o uso
que o Claude Code informou no fim: tokens de entrada, de cache e de saída, o custo equivalente em dólar pela tabela da API,
a duração e as voltas. Na assinatura não se paga por token; o custo equivalente é a medida que dá para comparar vídeos.
A porcentagem do limite da assinatura o Claude Code não informa nas chamadas automáticas.
"""
import json
from datetime import datetime
from pathlib import Path

ARQUIVO = "uso-da-ia.json"
CAMPOS = ("entrada", "cache_criado", "cache_lido", "saida", "custo_usd", "duracao_s", "voltas")


def ler(pasta: Path) -> list[dict]:
    try:
        dados = json.loads((Path(pasta) / ARQUIVO).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return dados if isinstance(dados, list) else []


def anotar(pasta: Path, etapa: str, modelo: str | None, esforco: str | None, uso: dict) -> None:
    """Acrescenta a chamada ao uso-da-ia.json da pasta. Nunca derruba a etapa: sem conseguir gravar, segue sem anotar."""
    registro = {"data": datetime.now().isoformat(timespec="seconds"), "etapa": etapa, "modelo": modelo, "esforco": esforco,
                **{c: uso.get(c, 0) for c in CAMPOS}}
    try:
        (Path(pasta) / ARQUIVO).write_text(json.dumps(ler(pasta) + [registro], ensure_ascii=False, indent=1),
                                           encoding="utf-8")
    except OSError:
        pass


def _tokens(r: dict) -> int:
    return int(r.get("entrada", 0)) + int(r.get("cache_criado", 0)) + int(r.get("cache_lido", 0)) + int(r.get("saida", 0))


def resumo(pasta: Path) -> dict | None:
    """O total do vídeo e cada etapa, na ordem em que rodaram pela primeira vez. None sem nada anotado."""
    registros = ler(pasta)
    if not registros:
        return None
    por_etapa: dict[str, dict] = {}
    for r in registros:
        e = por_etapa.setdefault(r.get("etapa") or "outra", {"etapa": r.get("etapa") or "outra", "chamadas": 0,
                                                             "tokens": 0, "saida": 0, "custo_usd": 0.0, "duracao_s": 0.0})
        e["chamadas"] += 1
        e["tokens"] += _tokens(r)
        e["saida"] += int(r.get("saida", 0))
        e["custo_usd"] += float(r.get("custo_usd", 0))
        e["duracao_s"] += float(r.get("duracao_s", 0))
    etapas = list(por_etapa.values())
    return {"chamadas": len(registros), "tokens": sum(e["tokens"] for e in etapas),
            "saida": sum(e["saida"] for e in etapas), "custo_usd": sum(e["custo_usd"] for e in etapas),
            "duracao_s": sum(e["duracao_s"] for e in etapas), "por_etapa": etapas}


def _numero(n: float) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.2f}".replace(".", ",") + " mi"
    if n >= 1_000:
        return f"{n / 1_000:.0f} mil"
    return str(int(n))


def frase(uso: dict) -> str:
    """A linha do log da etapa: "Uso do Claude: 1,23 mi de tokens (saída 45 mil), ~US$ 3,21 equivalente, 12,6 min"."""
    minutos = f"{float(uso.get('duracao_s', 0)) / 60:.1f}".replace(".", ",")
    custo = f"{float(uso.get('custo_usd', 0)):.2f}".replace(".", ",")
    return (f"Uso do Claude: {_numero(_tokens(uso))} de tokens (saída {_numero(int(uso.get('saida', 0)))}), "
            f"~US$ {custo} equivalente à API, {minutos} min.")
